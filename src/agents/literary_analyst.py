"""Main Literary Analyst Agent implementation using LangGraph."""

import logging
from typing import Dict, Any, Optional
from pathlib import Path
import time

from langgraph.graph import Graph, StateGraph, END
from langgraph.prebuilt import ToolExecutor

from .workflow_nodes import WorkflowNodes, AnalysisState
from ..utils.file_handlers import FileHandler
from ..utils.config import WORKFLOW_CONFIG

logger = logging.getLogger(__name__)

class LiteraryAnalystAgent:
    """Main agent class for literary analysis using graph-based workflows."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Literary Analyst Agent.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = config or WORKFLOW_CONFIG
        self.workflow_nodes = WorkflowNodes()
        self.graph = None
        self.file_handler = FileHandler()
        self._build_workflow()
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO if self.config.get("debug_mode", True) else logging.WARNING,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
    
    def _build_workflow(self):
        """Build the LangGraph workflow for literary analysis."""
        logger.info("Building literary analysis workflow...")
        
        # Create the state graph
        workflow = StateGraph(AnalysisState)
        
        # Add nodes
        workflow.add_node("ingest_text", self.workflow_nodes.ingest_text_node)
        workflow.add_node("create_embeddings", self.workflow_nodes.create_embeddings_node)
        workflow.add_node("query_analysis", self.workflow_nodes.query_analysis_node)
        workflow.add_node("retrieve_passages", self.workflow_nodes.retrieve_passages_node)
        workflow.add_node("analyze_characters", self.workflow_nodes.analyze_characters_node)
        workflow.add_node("synthesize_analysis", self.workflow_nodes.synthesize_analysis_node)
        workflow.add_node("generate_report", self.workflow_nodes.generate_report_node)
        
        # Define the workflow edges
        workflow.set_entry_point("ingest_text")
        workflow.add_edge("ingest_text", "create_embeddings")
        workflow.add_edge("create_embeddings", "query_analysis")
        workflow.add_edge("query_analysis", "retrieve_passages")
        workflow.add_edge("retrieve_passages", "analyze_characters")
        workflow.add_edge("analyze_characters", "synthesize_analysis")
        workflow.add_edge("synthesize_analysis", "generate_report")
        workflow.add_edge("generate_report", END)
        
        # Compile the graph
        self.graph = workflow.compile()
        logger.info("Literary analysis workflow built successfully")
    
    def load_book(self, file_path: str) -> Dict[str, Any]:
        """
        Load a book from file.
        
        Args:
            file_path: Path to the book file
            
        Returns:
            Dictionary with file information and loading status
        """
        logger.info(f"Loading book from: {file_path}")
        
        try:
            # Validate file
            if not self.file_handler.validate_file(file_path):
                raise ValueError(f"Invalid or unsupported file: {file_path}")
            
            # Get file info
            file_info = self.file_handler.get_file_info(file_path)
            
            # Read the file
            text_content = self.file_handler.read_file(file_path)
            
            if not text_content.strip():
                raise ValueError("File appears to be empty")
            
            # Store the loaded text
            self.current_book_text = text_content
            self.current_book_info = file_info
            
            logger.info(f"Successfully loaded book: {file_info['name']} ({file_info['size_mb']} MB)")
            
            return {
                "success": True,
                "file_info": file_info,
                "text_length": len(text_content),
                "word_count": len(text_content.split())
            }
            
        except Exception as e:
            logger.error(f"Failed to load book: {str(e)}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def analyze(self, query: str, book_text: Optional[str] = None) -> Dict[str, Any]:
        """
        Perform literary analysis on the loaded book.
        
        Args:
            query: Analysis query (e.g., "Analyze the theme of isolation")
            book_text: Optional book text (uses loaded book if not provided)
            
        Returns:
            Analysis results dictionary
        """
        logger.info(f"Starting literary analysis with query: {query}")
        
        try:
            # Use provided text or fall back to loaded book
            text_to_analyze = book_text or getattr(self, 'current_book_text', None)
            
            if not text_to_analyze:
                raise ValueError("No book text available. Please load a book first.")
            
            # Ensure LLM is ready
            if not self.workflow_nodes.llm_client.ensure_model_ready():
                raise RuntimeError("LLM model is not ready. Please ensure Ollama is running and the model is available.")
            
            # Initialize analysis state
            initial_state = AnalysisState(
                book_text=text_to_analyze,
                query=query,
                metadata={"analysis_start_time": time.time()}
            )
            
            # Execute the workflow
            logger.info("Executing analysis workflow...")
            final_state = self.graph.invoke(initial_state)
            
            # Calculate analysis time
            analysis_time = time.time() - final_state.metadata["analysis_start_time"]
            final_state.metadata["analysis_time_seconds"] = analysis_time
            
            logger.info(f"Analysis completed in {analysis_time:.2f} seconds")
            
            return {
                "success": True,
                "query": query,
                "report": final_state.final_report,
                "metadata": final_state.metadata,
                "character_analysis": final_state.character_analysis,
                "theme_analysis": final_state.theme_analysis,
                "retrieved_passages_count": len(final_state.retrieved_passages),
                "chunks_created": len(final_state.chunks)
            }
            
        except Exception as e:
            logger.error(f"Analysis failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "query": query
            }
    
    def quick_analysis(self, file_path: str, query: str) -> Dict[str, Any]:
        """
        Perform a complete analysis in one call.
        
        Args:
            file_path: Path to the book file
            query: Analysis query
            
        Returns:
            Complete analysis results
        """
        logger.info("Starting quick analysis...")
        
        # Load the book
        load_result = self.load_book(file_path)
        if not load_result["success"]:
            return load_result
        
        # Perform analysis
        analysis_result = self.analyze(query)
        
        # Combine results
        if analysis_result["success"]:
            analysis_result["file_info"] = load_result["file_info"]
        
        return analysis_result
    
    def save_report(self, analysis_result: Dict[str, Any], output_path: str) -> bool:
        """
        Save analysis report to file.
        
        Args:
            analysis_result: Result from analyze() method
            output_path: Path where to save the report
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if not analysis_result.get("success", False):
                logger.error("Cannot save report from failed analysis")
                return False
            
            report_content = analysis_result["report"]
            
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            logger.info(f"Report saved to: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save report: {str(e)}")
            return False
    
    def get_workflow_status(self) -> Dict[str, Any]:
        """
        Get status of workflow components.
        
        Returns:
            Status dictionary
        """
        try:
            # Test LLM connection
            llm_ready = self.workflow_nodes.llm_client.test_connection()
            model_available = self.workflow_nodes.llm_client.is_model_available()
            
            # Test embedding model
            embedding_info = self.workflow_nodes.embedding_model.get_model_info()
            
            # Test vector store
            vector_stats = self.workflow_nodes.vector_store.get_collection_stats()
            
            return {
                "llm_connection": llm_ready,
                "llm_model_available": model_available,
                "embedding_model": embedding_info,
                "vector_store": vector_stats,
                "workflow_built": self.graph is not None
            }
            
        except Exception as e:
            logger.error(f"Failed to get workflow status: {str(e)}")
            return {"error": str(e)}
    
    def reset_vector_store(self):
        """Reset the vector store by clearing all embeddings."""
        try:
            self.workflow_nodes.vector_store.reset_collection()
            logger.info("Vector store reset successfully")
        except Exception as e:
            logger.error(f"Failed to reset vector store: {str(e)}")
            raise
    
    def list_supported_themes(self) -> List[str]:
        """
        Get list of supported analysis themes.
        
        Returns:
            List of theme names
        """
        from ..utils.config import ANALYSIS_CONFIG
        return list(ANALYSIS_CONFIG["theme_keywords"].keys())
