"""
Vector Store Service using ChromaDB
Manages document storage and retrieval for the RAG system
"""
import os
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

import chromadb
from chromadb.config import Settings as ChromaSettings
from chromadb.utils import embedding_functions
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain.schema import Document
import numpy as np

from app.core.config import settings


class VectorStoreService:
    """
    Service for managing vector storage with ChromaDB
    Implements multimodal storage strategy for text and images
    """
    
    def __init__(self):
        # Initialize ChromaDB client
        self.chroma_client = chromadb.PersistentClient(
            path=settings.chroma_persist_directory,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Initialize OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(
            openai_api_key=settings.openai_api_key,
            model=settings.embedding_model
        )
        
        # Create or get collections
        self._initialize_collections()
        
    def _initialize_collections(self):
        """
        Initialize ChromaDB collections for different data types
        """
        # Main knowledge base collection
        self.knowledge_collection = self.chroma_client.get_or_create_collection(
            name=f"{settings.chroma_collection_name}_knowledge",
            metadata={"description": "Main knowledge base for AJE documents"},
            embedding_function=embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.openai_api_key,
                model_name=settings.embedding_model
            )
        )
        
        # Product images collection
        self.products_collection = self.chroma_client.get_or_create_collection(
            name=f"{settings.chroma_collection_name}_products",
            metadata={"description": "Product images and information"},
            embedding_function=embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.openai_api_key,
                model_name=settings.embedding_model
            )
        )
        
        # Visual content collection
        self.visual_collection = self.chroma_client.get_or_create_collection(
            name=f"{settings.chroma_collection_name}_visual",
            metadata={"description": "Visual content from documents"},
            embedding_function=embedding_functions.OpenAIEmbeddingFunction(
                api_key=settings.openai_api_key,
                model_name=settings.embedding_model
            )
        )
        
    def add_pdf_documents(self, processed_pdf: Dict[str, Any]) -> Dict[str, Any]:
        """
        Add processed PDF documents to the vector store
        """
        added_chunks = []
        
        try:
            # Process text and hybrid chunks
            for chunk in processed_pdf.get("chunks", []):
                chunk_id = chunk.get("chunk_id", str(uuid.uuid4()))
                
                # Prepare metadata
                metadata = {
                    "document_id": processed_pdf["document_id"],
                    "chunk_id": chunk_id,
                    "chunk_type": chunk.get("chunk_type", "text"),
                    "page_number": chunk.get("metadata", {}).get("page_number", 0),
                    "source": processed_pdf["metadata"].get("file_name", "unknown"),
                    "timestamp": datetime.utcnow().isoformat()
                }
                
                # Add additional metadata if available
                if "metadata" in chunk:
                    metadata.update({
                        k: v for k, v in chunk["metadata"].items()
                        if k not in metadata and not isinstance(v, (list, dict))
                    })
                
                # Add to knowledge collection
                self.knowledge_collection.add(
                    ids=[chunk_id],
                    documents=[chunk["content"]],
                    metadatas=[metadata],
                    embeddings=[chunk.get("embedding")] if "embedding" in chunk else None
                )
                
                added_chunks.append(chunk_id)
            
            # Process visual content separately
            for image in processed_pdf.get("images", []):
                if "descripcion_completa" in image:
                    visual_id = image.get("image_id", str(uuid.uuid4()))
                    
                    visual_metadata = {
                        "document_id": processed_pdf["document_id"],
                        "image_id": visual_id,
                        "page_number": image.get("page_number", 0),
                        "tipo": image.get("tipo", "unknown"),
                        "source": processed_pdf["metadata"].get("file_name", "unknown"),
                        "origin": image.get("source", "unknown"),
                        "has_graph": image.get("tiene_grafico", False),
                        "has_table": image.get("tiene_tabla", False),
                        "has_timeline": image.get("tiene_timeline", False),
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
                    # Store structured data as JSON string
                    if "datos_estructurados" in image:
                        visual_metadata["structured_data"] = json.dumps(
                            image["datos_estructurados"]
                        )
                    
                    self.visual_collection.add(
                        ids=[visual_id],
                        documents=[image["descripcion_completa"]],
                        metadatas=[visual_metadata]
                    )
            
            return {
                "success": True,
                "document_id": processed_pdf["document_id"],
                "chunks_added": len(added_chunks),
                "visuals_added": len(processed_pdf.get("images", []))
            }
            
        except Exception as e:
            print(f"Error adding PDF documents: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def add_product_images(self, processed_images: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Add processed product images to the vector store
        """
        added_products = []
        
        try:
            for product in processed_images:
                product_id = product.get("document_id", str(uuid.uuid4()))
                
                # Prepare metadata
                metadata = {
                    "product_id": product_id,
                    "image_path": product.get("image_path", ""),
                    "image_hash": product.get("image_hash", ""),
                    "marca": product["metadata"].get("marca", "No identificado"),
                    "marca_norm": product["metadata"].get("marca_norm", ""),
                    "sabor": product["metadata"].get("sabor", "No identificado"),
                    "sabor_norm": product["metadata"].get("sabor_norm", ""),
                    "pais_venta": product["metadata"].get("pais_venta", "No identificado"),
                    "tipo_bebida": product["metadata"].get("tipo_bebida", "No identificado"),
                    "tipo_bebida_norm": product["metadata"].get("tipo_bebida_norm", ""),
                    "presentacion": product["metadata"].get("presentacion", "No identificado"),
                    "timestamp": product["metadata"].get("processing_timestamp", 
                                                       datetime.utcnow().isoformat())
                }
                
                # Add keywords as JSON string
                if "keywords" in product:
                    metadata["keywords"] = json.dumps(product["keywords"])
                
                # Add to products collection
                self.products_collection.add(
                    ids=[product_id],
                    documents=[product.get("searchable_content", "")],
                    metadatas=[metadata],
                    embeddings=[product.get("embedding")] if "embedding" in product else None
                )
                
                added_products.append(product_id)
            
            return {
                "success": True,
                "products_added": len(added_products),
                "product_ids": added_products
            }
            
        except Exception as e:
            print(f"Error adding product images: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def search_knowledge(
        self, 
        query: str, 
        k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
        include_visual: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Search the knowledge base with multimodal retrieval
        """
        results = []
        
        try:
            # Search main knowledge collection
            knowledge_results = self.knowledge_collection.query(
                query_texts=[query],
                n_results=k,
                where=filter_dict if filter_dict else None,
                include=["documents", "metadatas", "distances"]
            )
            
            # Process knowledge results
            if knowledge_results["ids"][0]:
                for i, doc_id in enumerate(knowledge_results["ids"][0]):
                    result = {
                        "id": doc_id,
                        "content": knowledge_results["documents"][0][i],
                        "metadata": knowledge_results["metadatas"][0][i],
                        "score": 1 - knowledge_results["distances"][0][i],  # Convert distance to similarity
                        "source": "knowledge"
                    }
                    results.append(result)
            
            # Search visual collection if requested
            if include_visual:
                visual_results = self.visual_collection.query(
                    query_texts=[query],
                    n_results=min(3, k),  # Limit visual results
                    include=["documents", "metadatas", "distances"]
                )
                
                if visual_results["ids"][0]:
                    for i, doc_id in enumerate(visual_results["ids"][0]):
                        result = {
                            "id": doc_id,
                            "content": visual_results["documents"][0][i],
                            "metadata": visual_results["metadatas"][0][i],
                            "score": 1 - visual_results["distances"][0][i],
                            "source": "visual"
                        }
                        results.append(result)
            
            # Sort by score
            results.sort(key=lambda x: x["score"], reverse=True)
            
            return results[:k]
            
        except Exception as e:
            print(f"Error searching knowledge base: {e}")
            return []
    
    def search_products(
        self,
        query: str,
        k: int = 5,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Search product images collection
        """
        results = []
        
        try:
            # Build where clause from filters
            where_clause = None
            if filters:
                where_clause = {}
                for key, value in filters.items():
                    if not value:
                        continue
                    if key in {"marca", "sabor", "tipo_bebida"}:
                        # Use normalized fields to improve matching
                        where_clause[f"{key}_norm"] = str(value).strip().lower()
                    else:
                        where_clause[key] = value
                if not where_clause:
                    where_clause = None
            
            # Search products collection
            # Hybrid query: text similarity + metadata filter
            product_results = self.products_collection.query(
                query_texts=[query],
                n_results=k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            # Process results
            if product_results["ids"][0]:
                for i, doc_id in enumerate(product_results["ids"][0]):
                    result = {
                        "id": doc_id,
                        "content": product_results["documents"][0][i],
                        "metadata": product_results["metadatas"][0][i],
                        "score": 1 - product_results["distances"][0][i],
                        "source": "product"
                    }
                    results.append(result)
            
            return results
            
        except Exception as e:
            print(f"Error searching products: {e}")
            return []
    
    def hybrid_search(
        self,
        query: str,
        k: int = 10,
        search_products: bool = True,
        search_visual: bool = True,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search across all collections
        """
        all_results = []
        
        # Search knowledge base
        knowledge_results = self.search_knowledge(
            query, k=k, filter_dict=filters, include_visual=search_visual
        )
        all_results.extend(knowledge_results)
        
        # Search products if requested
        if search_products:
            product_results = self.search_products(query, k=k//2, filters=filters)
            all_results.extend(product_results)
        
        # Re-rank results using multiple factors
        ranked_results = self._rerank_results(all_results, query)
        
        return ranked_results[:k]
    
    def _rerank_results(
        self, 
        results: List[Dict[str, Any]], 
        query: str
    ) -> List[Dict[str, Any]]:
        """
        Re-rank results using multiple scoring factors
        """
        query_lower = query.lower()
        
        for result in results:
            # Base score from similarity
            final_score = result["score"] * 0.4
            
            # Source authority score
            source_scores = {
                "knowledge": 0.3,
                "visual": 0.2,
                "product": 0.1
            }
            final_score += source_scores.get(result["source"], 0)
            
            # Keyword matching bonus
            content_lower = result["content"].lower()
            keyword_matches = sum(
                1 for word in query_lower.split()
                if word in content_lower
            )
            final_score += min(keyword_matches * 0.05, 0.2)
            
            # Recency bonus (if timestamp available)
            if "timestamp" in result.get("metadata", {}):
                # Simple recency scoring (can be improved)
                final_score += 0.1
            
            result["final_score"] = final_score
        
        # Sort by final score
        results.sort(key=lambda x: x.get("final_score", 0), reverse=True)
        
        return results
    
    def get_document_by_id(self, doc_id: str, collection: str = "knowledge") -> Optional[Dict[str, Any]]:
        """
        Retrieve a specific document by ID
        """
        try:
            if collection == "knowledge":
                target_collection = self.knowledge_collection
            elif collection == "products":
                target_collection = self.products_collection
            elif collection == "visual":
                target_collection = self.visual_collection
            else:
                return None
            
            result = target_collection.get(
                ids=[doc_id],
                include=["documents", "metadatas"]
            )
            
            if result["ids"]:
                return {
                    "id": result["ids"][0],
                    "content": result["documents"][0],
                    "metadata": result["metadatas"][0]
                }
            
            return None
            
        except Exception as e:
            print(f"Error retrieving document: {e}")
            return None
    
    def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a collection (for testing/reset purposes)
        """
        try:
            self.chroma_client.delete_collection(name=collection_name)
            return True
        except Exception as e:
            print(f"Error deleting collection: {e}")
            return False
    
    def get_collection_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector store collections
        """
        try:
            stats = {
                "knowledge": self.knowledge_collection.count(),
                "products": self.products_collection.count(),
                "visual": self.visual_collection.count(),
                "total": 0
            }
            stats["total"] = sum([stats["knowledge"], stats["products"], stats["visual"]])
            
            return stats
            
        except Exception as e:
            print(f"Error getting collection stats: {e}")
            return {}

