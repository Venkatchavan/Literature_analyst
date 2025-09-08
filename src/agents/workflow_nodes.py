"""Workflow nodes for the literary analysis graph."""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import json

from ..data.text_processor import TextProcessor
from ..data.vector_store import VectorStore
from ..models.embeddings import EmbeddingModel
from ..models.llm_client import LlamaClient
from ..utils.config import ANALYSIS_CONFIG

logger = logging.getLogger(__name__)

@dataclass
class AnalysisState:
    """State object passed between workflow nodes."""
    book_text: str = ""
    query: str = ""
    chunks: List[Dict[str, Any]] = None
    embeddings_stored: bool = False
    retrieved_passages: List[Dict[str, Any]] = None
    character_analysis: Dict[str, Any] = None
    theme_analysis: Dict[str, Any] = None
    final_report: str = ""
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.chunks is None:
            self.chunks = []
        if self.retrieved_passages is None:
            self.retrieved_passages = []
        if self.character_analysis is None:
            self.character_analysis = {}
        if self.theme_analysis is None:
            self.theme_analysis = {}
        if self.metadata is None:
            self.metadata = {}

class WorkflowNodes:
    """Collection of workflow nodes for literary analysis."""
    
    def __init__(self):
        self.text_processor = TextProcessor()
        self.vector_store = VectorStore()
        self.embedding_model = EmbeddingModel()
        self.llm_client = LlamaClient()
        self.config = ANALYSIS_CONFIG
    
    def ingest_text_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 1: Ingest and chunk the literary text.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with chunks
        """
        logger.info("Starting text ingestion and chunking...")
        
        try:
            # Get text statistics
            stats = self.text_processor.get_text_statistics(state.book_text)
            state.metadata.update({"text_stats": stats})
            
            # Extract chapters if possible
            chapters = self.text_processor.extract_chapters(state.book_text)
            state.metadata.update({"chapters": len(chapters)})
            
            # Chunk the text
            chunks = self.text_processor.chunk_text(
                state.book_text,
                metadata={"source": "book", "total_chapters": len(chapters)}
            )
            
            state.chunks = chunks
            logger.info(f"Successfully created {len(chunks)} chunks")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to ingest text: {str(e)}")
            raise
    
    def create_embeddings_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 2: Create embeddings and store in vector database.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with embeddings stored
        """
        logger.info("Creating embeddings and storing in vector database...")
        
        try:
            if not state.chunks:
                raise ValueError("No chunks available for embedding")
            
            # Generate embeddings for all chunks
            texts = [chunk["text"] for chunk in state.chunks]
            embeddings = self.embedding_model.encode_texts(texts)
            
            # Store in vector database
            doc_ids = self.vector_store.add_documents(state.chunks, embeddings)
            
            # Update metadata
            for chunk, doc_id in zip(state.chunks, doc_ids):
                chunk["metadata"]["doc_id"] = doc_id
            
            state.embeddings_stored = True
            logger.info(f"Successfully stored {len(embeddings)} embeddings")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to create embeddings: {str(e)}")
            raise
    
    def query_analysis_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 3: Analyze the query and expand it with related terms.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with expanded query information
        """
        logger.info("Analyzing query and expanding with related terms...")
        
        try:
            # Expand query with theme keywords
            expanded_queries = self.embedding_model.expand_query_with_synonyms(
                state.query, 
                self.config["theme_keywords"]
            )
            
            # Identify the main theme
            main_theme = self._identify_main_theme(state.query)
            
            # Store query analysis in metadata
            state.metadata.update({
                "original_query": state.query,
                "expanded_queries": expanded_queries,
                "main_theme": main_theme,
                "related_keywords": self.config["theme_keywords"].get(main_theme, [])
            })
            
            logger.info(f"Identified main theme: {main_theme}")
            logger.info(f"Expanded to {len(expanded_queries)} query variations")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to analyze query: {str(e)}")
            raise
    
    def retrieve_passages_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 4: Retrieve relevant passages using vector similarity.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with retrieved passages
        """
        logger.info("Retrieving relevant passages...")
        
        try:
            if not state.embeddings_stored:
                raise ValueError("Embeddings not stored in vector database")
            
            all_passages = []
            expanded_queries = state.metadata.get("expanded_queries", [state.query])
            
            # Search with each expanded query
            for query in expanded_queries:
                query_embedding = self.embedding_model.encode_query(query)
                
                passages = self.vector_store.semantic_search_with_threshold(
                    query_embedding,
                    threshold=self.config["relevance_threshold"],
                    max_results=self.config["max_retrieved_chunks"] // len(expanded_queries)
                )
                
                all_passages.extend(passages)
            
            # Remove duplicates and sort by similarity
            unique_passages = {}
            for passage in all_passages:
                doc_id = passage["id"]
                if doc_id not in unique_passages or passage.get("similarity", 0) > unique_passages[doc_id].get("similarity", 0):
                    unique_passages[doc_id] = passage
            
            # Sort by similarity and limit results
            sorted_passages = sorted(
                unique_passages.values(),
                key=lambda x: x.get("similarity", 0),
                reverse=True
            )[:self.config["max_retrieved_chunks"]]
            
            state.retrieved_passages = sorted_passages
            logger.info(f"Retrieved {len(sorted_passages)} relevant passages")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to retrieve passages: {str(e)}")
            raise
    
    def analyze_characters_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 5: Analyze characters mentioned in retrieved passages.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with character analysis
        """
        logger.info("Analyzing characters in retrieved passages...")
        
        try:
            if not state.retrieved_passages:
                logger.warning("No passages retrieved for character analysis")
                return state
            
            # Extract character names from passages
            characters = self._extract_character_names(state.retrieved_passages)
            
            # Analyze each character
            character_analyses = {}
            for character in characters:
                analysis = self._analyze_single_character(character, state.retrieved_passages, state.query)
                character_analyses[character] = analysis
            
            state.character_analysis = character_analyses
            logger.info(f"Analyzed {len(characters)} characters")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to analyze characters: {str(e)}")
            raise
    
    def synthesize_analysis_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 6: Synthesize findings into a comprehensive analysis.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with theme analysis
        """
        logger.info("Synthesizing analysis across themes and characters...")
        
        try:
            # Prepare context for synthesis
            context = {
                "query": state.query,
                "main_theme": state.metadata.get("main_theme", "unknown"),
                "passages_count": len(state.retrieved_passages),
                "characters": list(state.character_analysis.keys()),
                "text_stats": state.metadata.get("text_stats", {})
            }
            
            # Generate thematic analysis
            theme_analysis = self._generate_theme_analysis(
                state.retrieved_passages,
                state.character_analysis,
                context
            )
            
            state.theme_analysis = theme_analysis
            logger.info("Completed synthesis of thematic analysis")
            
            return state
            
        except Exception as e:
            logger.error(f"Failed to synthesize analysis: {str(e)}")
            raise
    
    def generate_report_node(self, state: AnalysisState) -> AnalysisState:
        """
        Node 7: Generate final structured report in Markdown format.
        
        Args:
            state: Current analysis state
            
        Returns:
            Updated state with final report
        """
        logger.info("Generating final structured report...")
        
        try:
            report = self._generate_markdown_report(state)
            state.final_report = report
            
            logger.info("Successfully generated final report")
            return state
            
        except Exception as e:
            logger.error(f"Failed to generate report: {str(e)}")
            raise
    
    def _identify_main_theme(self, query: str) -> str:
        """Identify the main theme from the query."""
        query_lower = query.lower()
        
        for theme, keywords in self.config["theme_keywords"].items():
            if any(keyword in query_lower for keyword in keywords):
                return theme
        
        return "general"
    
    def _extract_character_names(self, passages: List[Dict[str, Any]]) -> List[str]:
        """Extract character names from passages using LLM."""
        # Combine passages for character extraction
        combined_text = "\n\n".join([p["text"] for p in passages[:5]])  # Limit for efficiency
        
        system_prompt = """You are a literary analysis assistant. Extract the names of main characters mentioned in the given text passages. Return only the character names, one per line, without any additional text or explanation."""
        
        user_prompt = f"""Extract the main character names from these literary passages:

{combined_text}

Character names:"""
        
        try:
            response = self.llm_client.generate(user_prompt, system_prompt)
            
            # Parse character names from response
            lines = response.strip().split('\n')
            characters = [line.strip() for line in lines if line.strip() and len(line.strip()) > 1]
            
            # Filter out common words that aren't names
            filtered_characters = []
            for char in characters:
                if char.istitle() and len(char) > 2 and char not in ['The', 'And', 'But', 'For']:
                    filtered_characters.append(char)
            
            return filtered_characters[:10]  # Limit to top 10 characters
            
        except Exception as e:
            logger.error(f"Failed to extract character names: {str(e)}")
            return []
    
    def _analyze_single_character(self, character: str, passages: List[Dict[str, Any]], query: str) -> Dict[str, Any]:
        """Analyze a single character based on retrieved passages."""
        # Find passages mentioning the character
        character_passages = []
        for passage in passages:
            if character.lower() in passage["text"].lower():
                character_passages.append(passage)
        
        if not character_passages:
            return {"analysis": f"No significant mentions of {character} found in retrieved passages."}
        
        # Combine character passages
        combined_text = "\n\n".join([p["text"] for p in character_passages[:3]])
        
        system_prompt = f"""You are a literary analysis expert. Analyze the character {character} based on the provided text passages in relation to the user's query. Focus on how this character relates to the theme or question being analyzed."""
        
        user_prompt = f"""Query: {query}

Character to analyze: {character}

Relevant passages:
{combined_text}

Provide a detailed analysis of {character} in relation to the query. Include:
1. How this character embodies or relates to the theme
2. Key passages or quotes that support your analysis
3. The character's role in developing the theme

Analysis:"""
        
        try:
            analysis = self.llm_client.generate(user_prompt, system_prompt)
            
            return {
                "analysis": analysis,
                "relevant_passages": len(character_passages),
                "key_mentions": character_passages[:2]  # Store top 2 passages
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze character {character}: {str(e)}")
            return {"analysis": f"Error analyzing {character}: {str(e)}"}
    
    def _generate_theme_analysis(self, passages: List[Dict[str, Any]], character_analysis: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Generate comprehensive thematic analysis."""
        system_prompt = """You are a literary scholar conducting a comprehensive thematic analysis. Synthesize the character analyses and textual evidence to provide deep insights into the literary work's treatment of the theme."""
        
        # Prepare character summaries
        character_summaries = ""
        for char, analysis in character_analysis.items():
            character_summaries += f"\n{char}: {analysis.get('analysis', 'No analysis available')}\n"
        
        user_prompt = f"""Query: {context['query']}
Main Theme: {context['main_theme']}
Number of analyzed passages: {context['passages_count']}

Character Analyses:
{character_summaries}

Based on the character analyses and textual evidence, provide a comprehensive thematic analysis that:
1. Synthesizes findings across all characters
2. Identifies patterns and connections in how the theme is developed
3. Discusses the author's treatment of the theme
4. Provides a cohesive interpretation supported by textual evidence

Thematic Analysis:"""
        
        try:
            analysis = self.llm_client.generate(user_prompt, system_prompt)
            
            return {
                "synthesis": analysis,
                "characters_analyzed": list(character_analysis.keys()),
                "passages_analyzed": len(passages),
                "main_theme": context["main_theme"]
            }
            
        except Exception as e:
            logger.error(f"Failed to generate theme analysis: {str(e)}")
            return {"synthesis": f"Error generating theme analysis: {str(e)}"}
    
    def _generate_markdown_report(self, state: AnalysisState) -> str:
        """Generate the final Markdown report."""
        report = f"""# Literary Analysis Report

## Query
{state.query}

## Overview
- **Main Theme**: {state.metadata.get('main_theme', 'General')}
- **Text Statistics**: {state.metadata.get('text_stats', {}).get('word_count', 'Unknown')} words, {state.metadata.get('text_stats', {}).get('character_count', 'Unknown')} characters
- **Chapters Identified**: {state.metadata.get('chapters', 'Unknown')}
- **Passages Analyzed**: {len(state.retrieved_passages)}
- **Characters Analyzed**: {len(state.character_analysis)}

## Thematic Analysis
{state.theme_analysis.get('synthesis', 'No thematic analysis available')}

## Character Analysis
"""
        
        for character, analysis in state.character_analysis.items():
            report += f"""
### {character}
{analysis.get('analysis', 'No analysis available')}

**Relevant Passages Found**: {analysis.get('relevant_passages', 0)}
"""
        
        report += f"""
## Supporting Evidence
The following passages were identified as most relevant to the query:

"""
        
        for i, passage in enumerate(state.retrieved_passages[:5], 1):
            similarity = passage.get('similarity', 0)
            report += f"""
### Passage {i} (Similarity: {similarity:.3f})
```
{passage['text'][:500]}{'...' if len(passage['text']) > 500 else ''}
```
"""
        
        report += f"""
## Methodology
- **Text Processing**: Chunked into {len(state.chunks)} semantic passages
- **Vector Search**: Used semantic similarity with threshold {self.config['relevance_threshold']}
- **Character Extraction**: Identified through LLM analysis of relevant passages
- **Thematic Synthesis**: Cross-character analysis synthesized through expert reasoning

---
*Generated by Literary Analyst Agent*
"""
        
        return report
