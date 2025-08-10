"""
Chatbot Service - Main orchestrator for the RAG system
Handles query processing, retrieval, and response generation
"""
import json
import re
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from enum import Enum

import openai
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import SystemMessage, HumanMessage, AIMessage

from app.core.config import settings
from app.services.vector_store import VectorStoreService


class QueryIntent(Enum):
    """Query intent classification"""
    INFORMATIVE = "informative"  # General information
    FACTUAL = "factual"  # Specific facts
    COMPARATIVE = "comparative"  # Comparisons
    QUANTITATIVE = "quantitative"  # Numbers and metrics
    TEMPORAL = "temporal"  # Time-related
    VISUAL = "visual"  # Requires visual response
    PRODUCT = "product"  # Product-specific


class ChatbotService:
    """
    Main chatbot service implementing multimodal RAG
    """
    
    def __init__(self):
        self.vector_store = VectorStoreService()
        self.llm = ChatOpenAI(
            model=settings.llm_model,
            temperature=settings.llm_temperature,
            openai_api_key=settings.openai_api_key
        )
        self.openai_client = openai.Client(api_key=settings.openai_api_key)
        
        # Initialize conversation history storage
        self.conversations = {}
        
    async def process_query(
        self,
        query: str,
        conversation_id: Optional[str] = None,
        include_images: bool = True
    ) -> Dict[str, Any]:
        """
        Process a user query and generate a response
        """
        try:
            # Analyze query intent
            intent = self._classify_query_intent(query)
            
            # Determine if visual response is needed
            needs_visual = self._needs_visual_response(query, intent)
            
            # Extract entities from query
            entities = self._extract_entities(query)
            
            # Perform retrieval based on intent
            retrieved_docs = self._retrieve_relevant_documents(
                query, intent, entities, needs_visual
            )
            
            # Generate response
            response = await self._generate_response(
                query, retrieved_docs, intent, needs_visual, conversation_id
            )
            
            # Add supporting visuals if needed
            if needs_visual and include_images:
                response["supporting_visuals"] = self._select_supporting_visuals(
                    retrieved_docs, query
                )
            
            # Store in conversation history
            if conversation_id:
                self._update_conversation_history(
                    conversation_id, query, response
                )
            
            return response
            
        except Exception as e:
            print(f"Error processing query: {e}")
            return {
                "response_text": "Lo siento, hubo un error procesando tu consulta. Por favor, intenta de nuevo.",
                "error": str(e),
                "confidence_score": 0.0
            }
    
    def _classify_query_intent(self, query: str) -> QueryIntent:
        """
        Classify the intent of the user query
        """
        query_lower = query.lower()
        
        # Check for visual indicators
        visual_keywords = ["mostrar", "ver", "gráfico", "imagen", "visualizar", 
                          "foto", "ilustrar", "dibujar"]
        if any(keyword in query_lower for keyword in visual_keywords):
            return QueryIntent.VISUAL
        
        # Check for product-related queries
        product_keywords = ["producto", "bebida", "sabor", "big cola", "sporade", 
                           "bio amayu", "volt", "botella", "lata"]
        if any(keyword in query_lower for keyword in product_keywords):
            return QueryIntent.PRODUCT
        
        # Check for temporal queries
        temporal_keywords = ["cuándo", "fecha", "año", "evolución", "historia", 
                            "cronología", "timeline"]
        if any(keyword in query_lower for keyword in temporal_keywords):
            return QueryIntent.TEMPORAL
        
        # Check for quantitative queries
        quantitative_keywords = ["cuánto", "porcentaje", "número", "cantidad", 
                                "cifra", "métrica", "%", "$"]
        if any(keyword in query_lower for keyword in quantitative_keywords):
            return QueryIntent.QUANTITATIVE
        
        # Check for comparative queries
        comparative_keywords = ["comparar", "diferencia", "versus", "vs", 
                               "mejor", "peor", "más", "menos"]
        if any(keyword in query_lower for keyword in comparative_keywords):
            return QueryIntent.COMPARATIVE
        
        # Check for specific factual queries
        factual_keywords = ["qué es", "quién", "dónde", "cuál", "cómo"]
        if any(keyword in query_lower for keyword in factual_keywords):
            return QueryIntent.FACTUAL
        
        # Default to informative
        return QueryIntent.INFORMATIVE
    
    def _needs_visual_response(self, query: str, intent: QueryIntent) -> bool:
        """
        Determine if the query requires visual elements in response
        """
        # Visual intent always needs images
        if intent == QueryIntent.VISUAL:
            return True
        
        # Product queries often benefit from images
        if intent == QueryIntent.PRODUCT:
            return True
        
        # Check for specific visual requests
        visual_patterns = [
            r"mostrar.*gráfico",
            r"ver.*imagen",
            r"cómo se ve",
            r"visualizar",
            r"ilustrar"
        ]
        
        for pattern in visual_patterns:
            if re.search(pattern, query.lower()):
                return True
        
        # Temporal and quantitative queries may benefit from charts
        if intent in [QueryIntent.TEMPORAL, QueryIntent.QUANTITATIVE]:
            complexity_keywords = ["evolución", "tendencia", "distribución", 
                                  "comparación", "proporción"]
            if any(keyword in query.lower() for keyword in complexity_keywords):
                return True
        
        return False
    
    def _extract_entities(self, query: str) -> Dict[str, List[str]]:
        """
        Extract named entities from the query
        """
        entities = {
            "brands": [],
            "products": [],
            "countries": [],
            "dates": [],
            "metrics": []
        }
        
        # Brand detection
        brands = ["aje", "big cola", "sporade", "bio amayu", "volt", "cielo", 
                 "pulp", "free tea"]
        for brand in brands:
            if brand in query.lower():
                entities["brands"].append(brand)
        
        # Product detection (brand + flavor tail)
        if entities["brands"]:
            for brand in entities["brands"]:
                if brand in query.lower():
                    tail = query.lower().split(brand, 1)[1].strip()
                    if tail:
                        entities["products"].append(tail)

        # Country detection
        countries = ["perú", "peru", "colombia", "venezuela", "ecuador", "brasil",
                    "méxico", "mexico", "costa rica", "guatemala", "nicaragua"]
        for country in countries:
            if country in query.lower():
                entities["countries"].append(country)
        
        # Date extraction (simple year detection)
        import re
        years = re.findall(r'\b(19|20)\d{2}\b', query)
        entities["dates"].extend(years)
        
        # Metric keywords
        metric_keywords = ["precio", "costo", "porcentaje", "mercado", "ventas"]
        for metric in metric_keywords:
            if metric in query.lower():
                entities["metrics"].append(metric)
        
        return entities
    
    def _retrieve_relevant_documents(
        self,
        query: str,
        intent: QueryIntent,
        entities: Dict[str, List[str]],
        needs_visual: bool
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant documents based on query analysis
        """
        # Build filters based on entities
        filters = {}
        if entities.get("brands"):
            filters["marca"] = {"$in": entities["brands"]}
        if entities.get("countries"):
            filters["pais_venta"] = {"$in": entities["countries"]}
        
        # Determine search strategy based on intent
        if intent == QueryIntent.PRODUCT:
            # 1) Try strict entity filter if user mentioned brand/flavor/type
            results = []
            if filters:
                results = self.vector_store.search_products(
                    query, k=10, filters=filters
                )
            # If user asked for exact product like "volt maracuyá", rewrite query to prefer product collection
            if not results and entities.get("products"):
                product_phrase = (
                    f"{entities['brands'][0]} {entities['products'][0]}" if entities['brands'] else entities['products'][0]
                )
                results = self.vector_store.search_products(product_phrase, k=10, filters=filters)
            # 2) If not enough, broaden without filters
            if len(results) < 5:
                broad = self.vector_store.search_products(query, k=10)
                # Merge unique by id
                seen = {r["id"] for r in results}
                results.extend([r for r in broad if r["id"] not in seen])
            # 3) Add a small amount of knowledge context for grounding
            knowledge_results = self.vector_store.search_knowledge(
                query, k=3, include_visual=False
            )
            results.extend(knowledge_results)
            
        elif intent == QueryIntent.VISUAL or needs_visual:
            # Prioritize visual content
            results = self.vector_store.hybrid_search(
                query, k=10, search_visual=True, search_products=True
            )
            
        elif intent in [QueryIntent.TEMPORAL, QueryIntent.QUANTITATIVE]:
            # Focus on knowledge base with visual support
            results = self.vector_store.search_knowledge(
                query, k=8, include_visual=True
            )
            
        else:
            # Standard hybrid search
            results = self.vector_store.hybrid_search(
                query, k=10, search_visual=needs_visual, 
                search_products=(intent == QueryIntent.COMPARATIVE)
            )
        
        return results
    
    async def _generate_response(
        self,
        query: str,
        retrieved_docs: List[Dict[str, Any]],
        intent: QueryIntent,
        needs_visual: bool,
        conversation_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Generate response using LLM with retrieved context
        """
        # Prepare context from retrieved documents
        context_parts = []
        sources = []
        
        for doc in retrieved_docs[:5]:  # Limit context to top 5 docs
            context_parts.append(f"[{doc['source'].upper()}]: {doc['content']}")
            
            # Track sources
            source_info = {
                "id": doc["id"],
                "source": doc["source"],
                "score": doc.get("score", 0)
            }
            if "page_number" in doc.get("metadata", {}):
                source_info["page"] = doc["metadata"]["page_number"]
            sources.append(source_info)
        
        context = "\n\n".join(context_parts)
        
        # Get conversation history if available
        history = ""
        if conversation_id and conversation_id in self.conversations:
            history_items = self.conversations[conversation_id][-3:]  # Last 3 exchanges
            history_parts = []
            for item in history_items:
                history_parts.append(f"Usuario: {item['query']}")
                history_parts.append(f"Asistente: {item['response']}")
            history = "\n".join(history_parts)
        
        # Build prompt based on intent
        system_prompt = self._build_system_prompt(intent, needs_visual)
        
        # Create the prompt
        prompt = f"""
        {system_prompt}
        
        CONTEXTO RELEVANTE:
        {context}
        
        {"HISTORIAL DE CONVERSACIÓN:" if history else ""}
        {history if history else ""}
        
        PREGUNTA DEL USUARIO:
        {query}
        
        INSTRUCCIONES DE RESPUESTA:
        1. Responde basándote ÚNICAMENTE en el contexto proporcionado
        2. Si el contexto no contiene la información, indícalo claramente
        3. Sé específico y menciona datos concretos cuando estén disponibles
        4. Si hay información visual relevante, menciónala
        5. Mantén un tono profesional pero amigable
        
        RESPUESTA:
        """
        
        # Generate response
        try:
            response = await self.llm.ainvoke(prompt)
            response_text = response.content
            
            # Calculate confidence based on retrieval scores
            avg_score = sum(doc.get("score", 0) for doc in retrieved_docs[:3]) / 3 if retrieved_docs else 0
            confidence_score = min(avg_score * 1.2, 1.0)  # Scale and cap at 1.0
            
            # Generate follow-up suggestions
            follow_ups = self._generate_follow_up_suggestions(query, intent, response_text)
            
            return {
                "response_text": response_text,
                "confidence_score": confidence_score,
                "sources": sources,
                "intent": intent.value,
                "suggested_follow_ups": follow_ups
            }
            
        except Exception as e:
            print(f"Error generating response: {e}")
            return {
                "response_text": "Lo siento, no pude generar una respuesta adecuada.",
                "confidence_score": 0.0,
                "error": str(e)
            }
    
    def _build_system_prompt(self, intent: QueryIntent, needs_visual: bool) -> str:
        """
        Build system prompt based on intent
        """
        base_prompt = """
        Eres un asistente inteligente especializado en AJE GROUP, una empresa 
        multinacional de bebidas. Tu conocimiento se basa en documentos oficiales 
        sobre la estrategia de internacionalización de AJE y su catálogo de productos.
        """
        
        intent_prompts = {
            QueryIntent.INFORMATIVE: """
            Proporciona información general clara y completa sobre el tema consultado.
            Estructura tu respuesta de manera lógica y fácil de entender.
            """,
            
            QueryIntent.FACTUAL: """
            Proporciona hechos específicos y precisos. Menciona fechas, nombres,
            lugares y cifras exactas cuando estén disponibles en el contexto.
            """,
            
            QueryIntent.COMPARATIVE: """
            Realiza comparaciones claras y objetivas. Destaca similitudes y diferencias.
            Usa datos específicos para respaldar las comparaciones cuando sea posible.
            """,
            
            QueryIntent.QUANTITATIVE: """
            Enfócate en proporcionar datos numéricos precisos. Incluye porcentajes,
            cifras de ventas, precios y otras métricas relevantes del contexto.
            """,
            
            QueryIntent.TEMPORAL: """
            Organiza la información cronológicamente. Menciona fechas específicas
            y describe la evolución temporal de los eventos o procesos.
            """,
            
            QueryIntent.VISUAL: """
            Describe los elementos visuales relevantes mencionados en el contexto.
            Si hay gráficos o tablas, explica los datos que contienen.
            """,
            
            QueryIntent.PRODUCT: """
            Proporciona información detallada sobre los productos consultados.
            Incluye sabores, presentaciones, características y mercados donde se venden.
            """
        }
        
        prompt = base_prompt + "\n" + intent_prompts.get(intent, "")
        
        if needs_visual:
            prompt += """
            Nota: El usuario puede estar interesado en contenido visual. 
            Si el contexto menciona gráficos, tablas o imágenes relevantes, 
            haz referencia a ellos en tu respuesta.
            """

        # Formato de salida UNIFICADO en Markdown
        prompt += """
        FORMATO OBLIGATORIO DE SALIDA (Markdown):
        - Usa encabezados con '###' para secciones.
        - Lista elementos con '-' o numeradas cuando corresponda.
        - Mantén frases concisas por línea; no devuelvas bloques planos.
        - No inventes ni añadas texto fuera del contexto.
        - Si la respuesta es sobre un PRODUCTO específico, usa:
          ### Producto
          - Marca: ...
          - Sabor: ...
          - Tipo de bebida: ...
          - Presentación: ...
          - Mensaje comercial: ...
        """
        
        return prompt
    
    def _select_supporting_visuals(
        self, 
        retrieved_docs: List[Dict[str, Any]], 
        query: str
    ) -> List[Dict[str, Any]]:
        """
        Select relevant visual content to accompany the response
        """
        visuals = []
        
        for doc in retrieved_docs:
            # Check if document is visual or has visual content
            if doc["source"] == "visual":
                visual = {
                    "visual_id": doc["id"],
                    "relevance_score": doc.get("score", 0),
                    "description": doc["content"][:200] + "...",
                    "metadata": doc.get("metadata", {})
                }
                
                # Extract key data points if available
                if "structured_data" in doc.get("metadata", {}):
                    try:
                        structured_data = json.loads(doc["metadata"]["structured_data"])
                        visual["key_data_points"] = structured_data[:3]  # Top 3 data points
                    except:
                        pass
                
                visuals.append(visual)
            
            elif doc["source"] == "product" and "image_path" in doc.get("metadata", {}):
                visual = {
                    "visual_id": doc["id"],
                    "image_path": doc["metadata"]["image_path"],
                    "relevance_score": doc.get("score", 0),
                    "description": f"Producto: {doc['metadata'].get('marca', '')} - {doc['metadata'].get('sabor', '')}",
                    "product_info": {
                        "marca": doc["metadata"].get("marca"),
                        "sabor": doc["metadata"].get("sabor"),
                        "presentacion": doc["metadata"].get("presentacion")
                    }
                }
                visuals.append(visual)
        
        # Sort by relevance and limit to top 3
        visuals.sort(key=lambda x: x["relevance_score"], reverse=True)
        return visuals[:3]
    
    def _generate_follow_up_suggestions(
        self, 
        query: str, 
        intent: QueryIntent,
        response: str
    ) -> List[str]:
        """
        Generate relevant follow-up question suggestions
        """
        suggestions = []
        
        # Intent-based suggestions
        if intent == QueryIntent.PRODUCT:
            suggestions.extend([
                "¿Qué otros sabores están disponibles?",
                "¿En qué países se vende este producto?",
                "¿Cuál es la diferencia de precio con la competencia?"
            ])
        elif intent == QueryIntent.TEMPORAL:
            suggestions.extend([
                "¿Cuál fue el siguiente paso en la expansión?",
                "¿Qué pasó antes de este evento?",
                "¿Cómo ha evolucionado hasta hoy?"
            ])
        elif intent == QueryIntent.COMPARATIVE:
            suggestions.extend([
                "¿Cuáles son las ventajas competitivas de AJE?",
                "¿Cómo se compara en otros mercados?",
                "¿Qué estrategia usa AJE para competir?"
            ])
        else:
            # Generic suggestions
            suggestions.extend([
                "¿Puedes darme más detalles sobre esto?",
                "¿Qué productos ofrece AJE en este mercado?",
                "¿Cuál es la estrategia de AJE al respecto?"
            ])
        
        # Filter out suggestions too similar to original query
        filtered_suggestions = []
        for suggestion in suggestions:
            similarity = len(set(query.lower().split()) & set(suggestion.lower().split()))
            if similarity < len(query.split()) * 0.5:
                filtered_suggestions.append(suggestion)
        
        return filtered_suggestions[:3]
    
    def _update_conversation_history(
        self,
        conversation_id: str,
        query: str,
        response: Dict[str, Any]
    ):
        """
        Update conversation history for context continuity
        """
        if conversation_id not in self.conversations:
            self.conversations[conversation_id] = []
        
        self.conversations[conversation_id].append({
            "timestamp": datetime.utcnow().isoformat(),
            "query": query,
            "response": response.get("response_text", ""),
            "intent": response.get("intent", "")
        })
        
        # Limit history to last 10 exchanges
        if len(self.conversations[conversation_id]) > 10:
            self.conversations[conversation_id] = self.conversations[conversation_id][-10:]
    
    def get_conversation_history(self, conversation_id: str) -> List[Dict[str, Any]]:
        """
        Get conversation history for a given ID
        """
        return self.conversations.get(conversation_id, [])

