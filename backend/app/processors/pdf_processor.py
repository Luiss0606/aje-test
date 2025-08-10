"""
PDF Processor for extracting text and images from PDF documents
Implements the multi-phase RAG strategy for AJE GROUP document
"""

import os
import json
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import uuid
from datetime import datetime
import asyncio

import PyPDF2
import pdfplumber
from pdf2image import convert_from_path
from PIL import Image
import numpy as np
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document
import openai
import logging
from app.core.config import settings

logger = logging.getLogger("processor.pdf")


class PDFProcessor:
    """
    Comprehensive PDF processor that extracts text, images, and metadata
    while preserving structure and relationships
    """

    def __init__(self):
        self.openai_client = openai.Client(api_key=settings.openai_api_key)
        # Async client for concurrent vision calls
        try:
            self.openai_async_client = openai.AsyncClient(
                api_key=settings.openai_api_key
            )
        except Exception:
            self.openai_async_client = None
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.openai_api_key, model=settings.embedding_model
        )
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            separators=["\n\n", "\n", ". ", " ", ""],
            length_function=len,
        )

    def process_pdf(self, pdf_path: str) -> Dict[str, Any]:
        """
        Main entry point for PDF processing
        Implements PHASE 1: INGESTION AND PREPROCESSING
        """
        import logging

        logger = logging.getLogger("processor.pdf")
        logger.info(f"Processing PDF: {pdf_path}")

        # Extract basic metadata
        metadata = self._extract_metadata(pdf_path)

        # Extract structured text
        text_content = self._extract_structured_text(pdf_path)

        # Extract images with coordinates
        images_data = self._extract_images_with_context(pdf_path)

        # Process images with LLM Vision (async for efficiency)
        processed_images = self._process_images_with_llm(images_data)
        if self.openai_async_client:
            try:
                processed_images = asyncio.run(
                    self._process_images_with_llm_async(images_data)
                )
            except RuntimeError:
                # If an event loop is already running, fallback to sync
                processed_images = self._process_images_with_llm(images_data)

        # Create text-image correlations
        correlations = self._create_text_image_correlations(
            text_content, processed_images
        )

        # Create intelligent chunks
        chunks = self._create_multimodal_chunks(
            text_content, processed_images, correlations
        )

        # Generate embeddings for chunks
        chunks_with_embeddings = self._generate_embeddings(chunks)

        return {
            "document_id": str(uuid.uuid4()),
            "metadata": metadata,
            "chunks": chunks_with_embeddings,
            "images": processed_images,
            "correlations": correlations,
            "processing_timestamp": datetime.utcnow().isoformat(),
        }

    def _extract_metadata(self, pdf_path: str) -> Dict[str, Any]:
        """Extract PDF metadata"""
        metadata = {
            "file_path": pdf_path,
            "file_name": Path(pdf_path).name,
            "file_size": os.path.getsize(pdf_path),
            "file_hash": self._calculate_file_hash(pdf_path),
        }

        try:
            with open(pdf_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)

                metadata.update(
                    {
                        "total_pages": len(pdf_reader.pages),
                        "title": pdf_reader.metadata.get("/Title", "Unknown"),
                        "author": pdf_reader.metadata.get("/Author", "Unknown"),
                        "subject": pdf_reader.metadata.get("/Subject", ""),
                        "creation_date": str(
                            pdf_reader.metadata.get("/CreationDate", "")
                        ),
                        "modification_date": str(
                            pdf_reader.metadata.get("/ModDate", "")
                        ),
                    }
                )
        except Exception as e:
            logger.exception(f"Error extracting metadata: {e}")

        return metadata

    def _extract_structured_text(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Extract text with structure preservation
        Returns list of page contents with structure
        """
        structured_text = []

        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    # Extract text with layout preservation
                    text = page.extract_text(layout=True, x_tolerance=3, y_tolerance=3)

                    # Extract tables if present
                    tables = page.extract_tables()

                    page_content = {
                        "page_number": page_num,
                        "text": text if text else "",
                        "tables": tables if tables else [],
                        "bbox": page.bbox,
                        "width": page.width,
                        "height": page.height,
                    }

                    # Identify sections and headings
                    page_content["sections"] = self._identify_sections(text)

                    structured_text.append(page_content)

        except Exception as e:
            logging.getLogger("processor.pdf").exception(
                "Error extracting structured text"
            )

        return structured_text

    def _extract_images_with_context(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        Extract images from PDF with their spatial context
        """
        images_data = []

        try:
            # Render each page as image for LLM vision analysis (no OCR)
            pages = convert_from_path(pdf_path, dpi=150)
            for page_num, page_img in enumerate(pages, 1):
                image_path = f"temp_page_{page_num}.png"
                page_img.save(image_path)

                images_data.append(
                    {
                        "page_number": page_num,
                        "image_path": image_path,
                        "width": page_img.width,
                        "height": page_img.height,
                        "image_id": str(uuid.uuid4()),
                        "source": "pdf_page_render",
                    }
                )

        except Exception as e:
            logging.getLogger("processor.pdf").exception("Error extracting images")

        return images_data

    def _process_images_with_llm(
        self, images_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Process images with LLM Vision for content extraction
        Implements sophisticated image analysis
        """
        processed_images = []

        for image_data in images_data:
            try:
                # Open and prepare image
                with open(image_data["image_path"], "rb") as image_file:
                    import base64

                    image_base64 = base64.b64encode(image_file.read()).decode("utf-8")

                # Analyze image with GPT-4 Vision
                analysis_prompt = """
                Analiza esta imagen (página renderizada de un PDF en español) del documento sobre AJE GROUP.
                Idioma del contenido: Español. Responde en español.

                RESTRICCIONES IMPORTANTES:
                - No traduzcas ni resumas el contenido textual de la página.
                - No inventes información. Describe únicamente lo visible.
                - No apliques OCR adicional; limita tu análisis a lo que puedas ver.

                INSTRUCCIONES:
                1. Identifica el tipo de visualización (gráfico, tabla, timeline, diagrama, foto, página_texto)
                2. Lista datos específicos visibles (números, fechas, porcentajes, categorías, nombres propios)
                3. Describe relaciones y patrones observables
                4. Genera un título descriptivo breve y palabras clave
                5. Si detectas timeline/cronología, devuelve pares (evento, fecha)

                FORMATO DE RESPUESTA JSON:
                {
                    "tipo": "gráfico_barras|gráfico_torta|tabla|timeline|diagrama|foto|página_texto",
                    "titulo": "...",
                    "descripcion_completa": "...",
                    "datos_estructurados": [ { "clave": "...", "valor": "..." } ],
                    "patrones_identificados": ["..."],
                    "contexto_empresarial": "...",
                    "palabras_clave": ["..."],
                    "elementos_destacados": ["..."],
                    "tiene_grafico": true/false,
                    "tiene_tabla": true/false,
                    "tiene_timeline": true/false
                }
                """

                response = self.openai_client.chat.completions.create(
                    model=settings.llm_vision_model,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": analysis_prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{image_base64}",
                                        "detail": "high",
                                    },
                                },
                            ],
                        }
                    ],
                    temperature=1,
                    response_format={"type": "json_object"},
                )

                analysis_result = json.loads(response.choices[0].message.content)

                # Merge with original image data
                processed_image = {**image_data, **analysis_result}
                processed_images.append(processed_image)

            except Exception as e:
                logging.getLogger("processor.pdf").exception(
                    "Error processing image with LLM"
                )
                processed_images.append(image_data)

        return processed_images

    async def _process_images_with_llm_async(
        self, images_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Async version: process images concurrently using OpenAI async client"""
        if not self.openai_async_client:
            return self._process_images_with_llm(images_data)

        import base64

        async def analyze(image_data: Dict[str, Any]) -> Dict[str, Any]:
            try:
                async with aiofiles.open(image_data["image_path"], "rb") as f:  # type: ignore
                    raw = await f.read()
                image_base64 = base64.b64encode(raw).decode("utf-8")

                analysis_prompt = (
                    "Analiza esta imagen (página renderizada de un PDF en español) del documento sobre AJE GROUP.\n"
                    "Idioma: Español. No traduzcas ni resumas. No inventes. Sin OCR adicional.\n"
                    "Devuelve JSON con los campos del esquema indicado (tipo, titulo, descripcion_completa, datos_estructurados, patrones_identificados, contexto_empresarial, palabras_clave, elementos_destacados, tiene_grafico, tiene_tabla, tiene_timeline)."
                )

                resp = await self.openai_async_client.chat.completions.create(
                    model=settings.llm_vision_model,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": analysis_prompt},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/png;base64,{image_base64}",
                                        "detail": "high",
                                    },
                                },
                            ],
                        }
                    ],
                    response_format={"type": "json_object"},
                )
                analysis_result = json.loads(resp.choices[0].message.content)
                return {**image_data, **analysis_result}
            except Exception as e:
                print(f"Async image analysis error: {e}")
                return image_data

        # Limit concurrency
        semaphore = asyncio.Semaphore(max(1, settings.image_analysis_batch_size))

        async def sem_task(img: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                return await analyze(img)

        # Lazy import to avoid optional dependency when sync-only
        import aiofiles  # type: ignore

        tasks = [sem_task(img) for img in images_data]
        return await asyncio.gather(*tasks)

    def _create_text_image_correlations(
        self, text_content: List[Dict[str, Any]], processed_images: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Create correlations between text and images
        Implements proximity and semantic analysis
        """
        correlations = []

        for image in processed_images:
            page_num = image["page_number"]

            # Get text from same page
            page_text = next(
                (p["text"] for p in text_content if p["page_number"] == page_num), ""
            )

            # Find references to figures/tables in text
            references = self._find_visual_references(page_text)

            # Semantic similarity between text and image description
            if "descripcion_completa" in image:
                similarity_score = self._calculate_semantic_similarity(
                    page_text, image["descripcion_completa"]
                )
            else:
                similarity_score = 0.0

            correlation = {
                "image_id": image["image_id"],
                "page_number": page_num,
                "text_references": references,
                "semantic_similarity": similarity_score,
                "relation_type": self._determine_relation_type(
                    references, similarity_score
                ),
            }

            correlations.append(correlation)

        return correlations

    def _create_multimodal_chunks(
        self,
        text_content: List[Dict[str, Any]],
        processed_images: List[Dict[str, Any]],
        correlations: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """
        Create intelligent chunks combining text and visual information
        Implements PHASE 2: INTELLIGENT SEGMENTATION
        """
        chunks = []
        chunk_id = 0

        # Process each page
        for page_data in text_content:
            page_num = page_data["page_number"]
            page_text = page_data["text"]

            # Get images from this page
            page_images = [
                img for img in processed_images if img["page_number"] == page_num
            ]

            # Split text into chunks
            if page_text:
                text_chunks = self.text_splitter.split_text(page_text)

                for text_chunk in text_chunks:
                    # Determine chunk type
                    chunk_type = self._determine_chunk_type(text_chunk, page_images)

                    # Create chunk metadata
                    chunk_metadata = {
                        "chunk_id": f"chunk_{chunk_id}",
                        "page_number": page_num,
                        "chunk_type": chunk_type,
                        "has_visual": len(page_images) > 0,
                        "sections": page_data.get("sections", []),
                    }

                    # Add visual information if hybrid
                    if chunk_type == "hybrid" and page_images:
                        chunk_metadata["related_images"] = [
                            {
                                "image_id": img["image_id"],
                                "description": img.get("descripcion_completa", ""),
                                "data": img.get("datos_estructurados", []),
                            }
                            for img in page_images
                        ]

                    chunk = {
                        "chunk_id": chunk_metadata["chunk_id"],
                        "content": text_chunk,
                        "metadata": chunk_metadata,
                        "chunk_type": chunk_type,
                    }

                    chunks.append(chunk)
                    chunk_id += 1

            # Create pure visual chunks for images
            for image in page_images:
                visual_chunk = {
                    "chunk_id": f"chunk_{chunk_id}",
                    "content": image.get("descripcion_completa", ""),
                    "metadata": {
                        "chunk_id": f"chunk_{chunk_id}",
                        "page_number": page_num,
                        "chunk_type": "visual",
                        "image_id": image["image_id"],
                        "image_data": image,
                    },
                    "chunk_type": "visual",
                }

                chunks.append(visual_chunk)
                chunk_id += 1

        return chunks

    def _generate_embeddings(
        self, chunks: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Generate embeddings for all chunks
        """
        chunks_with_embeddings = []

        for chunk in chunks:
            try:
                # Generate embedding for chunk content
                embedding = self.embeddings.embed_query(chunk["content"])

                chunk_with_embedding = {**chunk, "embedding": embedding}

                chunks_with_embeddings.append(chunk_with_embedding)

            except Exception as e:
                print(f"Error generating embedding for chunk: {e}")
                chunks_with_embeddings.append(chunk)

        return chunks_with_embeddings

    # Helper methods
    def _calculate_file_hash(self, file_path: str) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()

    def _identify_sections(self, text: str) -> List[str]:
        """Identify section headers in text"""
        sections = []
        if text:
            lines = text.split("\n")
            for line in lines:
                # Simple heuristic: lines in uppercase or starting with numbers
                if line.strip() and (line.isupper() or line[0].isdigit()):
                    sections.append(line.strip())
        return sections

    def _find_visual_references(self, text: str) -> List[str]:
        """Find references to figures, tables, or graphs in text"""
        import re

        references = []

        patterns = [
            r"[Ff]igura\s+\d+",
            r"[Tt]abla\s+\d+",
            r"[Gg]ráfico\s+\d+",
            r"[Vv]er\s+gráfico",
            r"[Cc]omo\s+muestra",
            r"[Ss]egún\s+el\s+gráfico",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            references.extend(matches)

        return references

    def _calculate_semantic_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity between two texts using embeddings"""
        try:
            embedding1 = self.embeddings.embed_query(text1[:1000])  # Limit length
            embedding2 = self.embeddings.embed_query(text2[:1000])

            # Cosine similarity
            dot_product = np.dot(embedding1, embedding2)
            norm1 = np.linalg.norm(embedding1)
            norm2 = np.linalg.norm(embedding2)

            similarity = dot_product / (norm1 * norm2)
            return float(similarity)

        except Exception as e:
            logging.getLogger("processor.pdf").exception("Error calculating similarity")
            return 0.0

    def _determine_relation_type(self, references: List[str], similarity: float) -> str:
        """Determine the type of relation between text and image"""
        if references:
            return "illustrates"
        elif similarity > 0.7:
            return "complements"
        elif similarity > 0.5:
            return "validates"
        else:
            return "independent"

    def _determine_chunk_type(
        self, text_chunk: str, page_images: List[Dict[str, Any]]
    ) -> str:
        """Determine if chunk should be text, visual, or hybrid"""
        if not page_images:
            return "text"

        # Check if text references images
        references = self._find_visual_references(text_chunk)
        if references:
            return "hybrid"

        # Check for data patterns that might relate to images
        import re

        has_numbers = bool(re.search(r"\d+[%$]|\d{4}|\d+\.\d+", text_chunk))
        has_comparison_words = any(
            word in text_chunk.lower()
            for word in ["comparación", "versus", "diferencia", "evolución"]
        )

        if has_numbers and has_comparison_words:
            return "hybrid"

        return "text"
