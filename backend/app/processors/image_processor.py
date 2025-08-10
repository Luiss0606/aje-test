"""
Image Processor for analyzing AJE product images
Extracts flavor, country of sale, beverage type, and commercial message
"""
import os
import json
import base64
import hashlib
from typing import List, Dict, Any, Optional
from pathlib import Path
import uuid
from datetime import datetime
from PIL import Image
import io

import openai
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document

from app.core.config import settings


class ImageProcessor:
    """
    Process product images to extract relevant information using LLM Vision
    """
    
    def __init__(self):
        self.openai_client = openai.Client(api_key=settings.openai_api_key)
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.openai_api_key,
            model=settings.embedding_model
        )
        self.processed_products = {}  # Cache for duplicate detection
        
    def process_product_images(self, image_paths: List[str]) -> List[Dict[str, Any]]:
        """
        Process multiple product images and extract information
        """
        processed_images = []
        
        # Process in batches for efficiency
        batch_size = settings.image_analysis_batch_size
        for i in range(0, len(image_paths), batch_size):
            batch = image_paths[i:i + batch_size]
            batch_results = self._process_batch(batch)
            processed_images.extend(batch_results)
            
        return processed_images
    
    def _process_batch(self, image_paths: List[str]) -> List[Dict[str, Any]]:
        """
        Process a batch of images
        """
        results = []
        
        for image_path in image_paths:
            try:
                result = self._analyze_single_image(image_path)
                if result:
                    results.append(result)
            except Exception as e:
                print(f"Error processing image {image_path}: {e}")
                
        return results
    
    def _analyze_single_image(self, image_path: str) -> Optional[Dict[str, Any]]:
        """
        Analyze a single product image using GPT-4 Vision
        """
        try:
            # Check if image exists
            if not os.path.exists(image_path):
                print(f"Image not found: {image_path}")
                return None
            
            # Calculate image hash for duplicate detection
            image_hash = self._calculate_image_hash(image_path)
            
            # Check if already processed
            if image_hash in self.processed_products:
                print(f"Image already processed: {image_path}")
                return self.processed_products[image_hash]
            
            # Prepare image for analysis (LLM vision only; no OCR)
            image_base64 = self._prepare_image(image_path)
            
            # Analyze with GPT-4 Vision
            analysis_prompt = """
            Analiza esta imagen de un producto de bebida AJE GROUP.
            
            INSTRUCCIONES:
            Extrae ÚNICAMENTE la siguiente información:
            1. SABOR: El sabor específico del producto (ej: cola, limón, naranja, tropical, etc.)
            2. PAÍS DE VENTA: Si es visible, el país donde se vende (buscar texto, banderas, indicadores)
            3. TIPO DE BEBIDA: Categoría (gaseosa, agua, energizante, jugo, té, etc.)
            4. MENSAJE COMERCIAL: Slogan o mensaje publicitario principal visible
            5. MARCA: Nombre de la marca del producto (Big Cola, Sporade, Bio Amayu, etc.)
            6. PRESENTACIÓN: Tamaño/volumen si es visible (350ml, 500ml, 1L, etc.)
            7. CARACTERÍSTICAS ESPECIALES: Sin azúcar, light, zero, etc. si aplica
            
            IMPORTANTE:
            - Si no puedes determinar algún campo con certeza, usa "No identificado"
            - Sé específico y conciso
            - Extrae información SOLO de elementos visibles en la imagen
            
            FORMATO DE RESPUESTA JSON:
            {
                "marca": "nombre de la marca",
                "sabor": "sabor identificado",
                "pais_venta": "país o No identificado",
                "tipo_bebida": "categoría de bebida",
                "mensaje_comercial": "slogan o mensaje principal",
                "presentacion": "tamaño/volumen",
                "caracteristicas_especiales": ["lista de características"],
                "color_predominante": "color principal del producto",
                "nombre_producto_completo": "nombre completo del producto"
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
                                    "detail": "high"
                                }
                            }
                        ]
                    }
                ],
                temperature=1,  # Lower temperature for more consistent extraction
                response_format={"type": "json_object"}
            )
            
            # Parse response
            analysis = json.loads(response.choices[0].message.content)
            
            # Create product document
            product_doc = self._create_product_document(
                image_path, image_hash, analysis
            )
            
            # Cache to avoid reprocessing
            self.processed_products[image_hash] = product_doc
            
            return product_doc
            
        except Exception as e:
            print(f"Error analyzing image {image_path}: {e}")
            return None
    
    def _prepare_image(self, image_path: str) -> str:
        """
        Prepare image for LLM analysis by resizing if needed and converting to base64
        """
        with Image.open(image_path) as img:
            # Convert to RGB if necessary
            if img.mode not in ('RGB', 'RGBA'):
                img = img.convert('RGB')
            
            # Resize if too large
            max_dim = settings.image_max_dimension
            if img.width > max_dim or img.height > max_dim:
                img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
            
            # Convert to base64
            buffer = io.BytesIO()
            img.save(buffer, format='PNG')
            buffer.seek(0)
            return base64.b64encode(buffer.read()).decode('utf-8')
    
    def _calculate_image_hash(self, image_path: str) -> str:
        """
        Calculate perceptual hash of image for duplicate detection
        """
        with Image.open(image_path) as img:
            # Resize to small size for hash
            img = img.convert('L').resize((8, 8), Image.Resampling.LANCZOS)
            
            # Calculate average pixel value
            pixels = list(img.getdata())
            avg = sum(pixels) / len(pixels)
            
            # Create binary hash
            bits = ''.join('1' if pixel > avg else '0' for pixel in pixels)
            
            # Convert to hex
            return hex(int(bits, 2))[2:].zfill(16)
    
    def _create_product_document(
        self, 
        image_path: str, 
        image_hash: str,
        analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Create a structured document for the product
        """
        # Generate searchable content
        searchable_content = self._generate_searchable_content(analysis)
        
        # Generate embedding
        try:
            embedding = self.embeddings.embed_query(searchable_content)
        except Exception as e:
            print(f"Error generating embedding: {e}")
            embedding = None
        
        # Create document
        document = {
            "document_id": str(uuid.uuid4()),
            "document_type": "product_image",
            "image_path": image_path,
            "image_hash": image_hash,
            "file_name": Path(image_path).name,
            "analysis": analysis,
            "searchable_content": searchable_content,
            "embedding": embedding,
            "metadata": {
                "marca": analysis.get("marca", "No identificado"),
                "marca_norm": str(analysis.get("marca", "")).strip().lower(),
                "sabor": analysis.get("sabor", "No identificado"),
                "sabor_norm": str(analysis.get("sabor", "")).strip().lower(),
                "pais_venta": analysis.get("pais_venta", "No identificado"),
                "tipo_bebida": analysis.get("tipo_bebida", "No identificado"),
                "tipo_bebida_norm": str(analysis.get("tipo_bebida", "")).strip().lower(),
                "presentacion": analysis.get("presentacion", "No identificado"),
                "processing_timestamp": datetime.utcnow().isoformat()
            },
            "keywords": self._extract_keywords(analysis)
        }
        
        return document
    
    def _generate_searchable_content(self, analysis: Dict[str, Any]) -> str:
        """
        Generate a searchable text representation of the product
        """
        parts = []
        
        # Add brand and product name
        if analysis.get("marca") != "No identificado":
            parts.append(f"Marca: {analysis['marca']}")
        
        if analysis.get("nombre_producto_completo"):
            parts.append(f"Producto: {analysis['nombre_producto_completo']}")
        
        # Add flavor
        if analysis.get("sabor") != "No identificado":
            parts.append(f"Sabor: {analysis['sabor']}")
        
        # Add type
        if analysis.get("tipo_bebida") != "No identificado":
            parts.append(f"Tipo de bebida: {analysis['tipo_bebida']}")
        
        # Add size
        if analysis.get("presentacion") != "No identificado":
            parts.append(f"Presentación: {analysis['presentacion']}")
        
        # Add commercial message
        if analysis.get("mensaje_comercial") != "No identificado":
            parts.append(f"Mensaje: {analysis['mensaje_comercial']}")
        
        # Add special characteristics
        if analysis.get("caracteristicas_especiales"):
            chars = ", ".join(analysis["caracteristicas_especiales"])
            parts.append(f"Características: {chars}")
        
        # Add country if identified
        if analysis.get("pais_venta") != "No identificado":
            parts.append(f"País de venta: {analysis['pais_venta']}")
        
        return " | ".join(parts)
    
    def _extract_keywords(self, analysis: Dict[str, Any]) -> List[str]:
        """
        Extract keywords for improved search
        """
        keywords = []
        
        # Add brand variations
        marca = analysis.get("marca", "")
        if marca and marca != "No identificado":
            keywords.append(marca.lower())
            keywords.append(marca.replace(" ", "").lower())
        
        # Add flavor keywords
        sabor = analysis.get("sabor", "")
        if sabor and sabor != "No identificado":
            keywords.append(sabor.lower())
            # Add flavor variations
            flavor_variations = {
                "cola": ["cola", "kola", "negra"],
                "limón": ["limon", "lemon", "lima"],
                "naranja": ["naranja", "orange"],
                "tropical": ["tropical", "frutas", "mixta"],
                "manzana": ["manzana", "apple"],
                "uva": ["uva", "grape", "morada"]
            }
            for key, variations in flavor_variations.items():
                if key in sabor.lower():
                    keywords.extend(variations)
        
        # Add type keywords
        tipo = analysis.get("tipo_bebida", "")
        if tipo and tipo != "No identificado":
            keywords.append(tipo.lower())
            # Add type variations
            type_variations = {
                "gaseosa": ["gaseosa", "soda", "refresco", "carbonatada"],
                "energizante": ["energizante", "energy", "energética"],
                "jugo": ["jugo", "juice", "néctar"],
                "agua": ["agua", "water", "hidratante"],
                "té": ["te", "tea", "infusión"]
            }
            for key, variations in type_variations.items():
                if key in tipo.lower():
                    keywords.extend(variations)
        
        # Add special characteristics
        for char in analysis.get("caracteristicas_especiales", []):
            if char:
                keywords.append(char.lower())
        
        # Remove duplicates
        return list(set(keywords))
    
    def process_directory(self, directory_path: str) -> List[Dict[str, Any]]:
        """
        Process all images in a directory and its subdirectories
        """
        image_extensions = {'.jpg', '.jpeg', '.png', '.gif', '.bmp'}
        image_paths = []
        
        # Collect all image paths
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                if Path(file).suffix.lower() in image_extensions:
                    image_paths.append(os.path.join(root, file))
        
        print(f"Found {len(image_paths)} images to process")
        
        # Process all images
        return self.process_product_images(image_paths)

