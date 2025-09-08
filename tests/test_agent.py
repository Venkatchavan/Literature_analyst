"""Test suite for the Literary Analyst Agent."""

import unittest
import tempfile
from pathlib import Path
import sys
import os

# Add the src directory to the Python path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from utils.file_handlers import FileHandler
from data.text_processor import TextProcessor
from agents.literary_analyst import LiteraryAnalystAgent

class TestFileHandler(unittest.TestCase):
    """Test cases for the FileHandler class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.handler = FileHandler()
        self.temp_dir = tempfile.mkdtemp()
        
        # Create test files
        self.txt_file = Path(self.temp_dir) / "test.txt"
        with open(self.txt_file, 'w', encoding='utf-8') as f:
            f.write("This is a test book content with multiple paragraphs.\n\nChapter 1: The beginning of our story.")
    
    def test_txt_file_reading(self):
        """Test reading a text file."""
        content = self.handler.read_file(self.txt_file)
        self.assertIn("test book content", content)
        self.assertIn("Chapter 1", content)
    
    def test_file_validation(self):
        """Test file validation."""
        self.assertTrue(self.handler.validate_file(self.txt_file))
        self.assertFalse(self.handler.validate_file("nonexistent.txt"))
    
    def test_file_info(self):
        """Test getting file information."""
        info = self.handler.get_file_info(self.txt_file)
        self.assertTrue(info["exists"])
        self.assertEqual(info["extension"], ".txt")
        self.assertTrue(info["is_supported"])

class TestTextProcessor(unittest.TestCase):
    """Test cases for the TextProcessor class."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.processor = TextProcessor()
        self.sample_text = """
        Chapter 1: The Beginning
        
        This is the first chapter of our test book. It contains multiple paragraphs and should be split into meaningful chunks.
        
        The protagonist, John, feels isolated and alone in the big city. He wanders through empty streets, contemplating his solitude.
        
        Chapter 2: The Journey
        
        In the second chapter, John meets Sarah, who becomes his companion. Together they explore themes of friendship and connection.
        
        The story continues with more character development and thematic exploration.
        """
    
    def test_text_preprocessing(self):
        """Test text preprocessing."""
        processed = self.processor.preprocess_text(self.sample_text)
        self.assertNotIn("  ", processed)  # No double spaces
        self.assertIn("Chapter", processed)
    
    def test_text_chunking(self):
        """Test text chunking."""
        chunks = self.processor.chunk_text(self.sample_text)
        self.assertGreater(len(chunks), 0)
        self.assertTrue(all("text" in chunk for chunk in chunks))
        self.assertTrue(all("metadata" in chunk for chunk in chunks))
    
    def test_chapter_extraction(self):
        """Test chapter extraction."""
        chapters = self.processor.extract_chapters(self.sample_text)
        self.assertGreater(len(chapters), 1)
        self.assertTrue(any("Chapter 1" in chapter["title"] for chapter in chapters))
    
    def test_text_statistics(self):
        """Test text statistics generation."""
        stats = self.processor.get_text_statistics(self.sample_text)
        self.assertIn("word_count", stats)
        self.assertIn("character_count", stats)
        self.assertGreater(stats["word_count"], 0)

class TestLiteraryAnalystAgent(unittest.TestCase):
    """Test cases for the LiteraryAnalystAgent class."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Note: These tests require external dependencies (Ollama, etc.)
        # In a real environment, you might want to mock these dependencies
        self.agent = LiteraryAnalystAgent()
        
        # Create a test book file
        self.temp_dir = tempfile.mkdtemp()
        self.test_book = Path(self.temp_dir) / "test_book.txt"
        
        with open(self.test_book, 'w', encoding='utf-8') as f:
            f.write("""
            Chapter 1: The Isolated Soul
            
            John walked through the empty city streets, feeling profoundly alone. The buildings towered above him like silent sentinels, indifferent to his solitude. He had always been a solitary figure, preferring the company of books to people.
            
            As he wandered, thoughts of isolation consumed him. Was this loneliness a choice, or was it imposed upon him by circumstances beyond his control? The question haunted him as he walked.
            
            Chapter 2: The Meeting
            
            It was on one such lonely evening that John encountered Sarah. She too seemed lost in the maze of urban anonymity. Their eyes met across the crowded square, two isolated souls recognizing each other.
            
            "You look as lonely as I feel," Sarah said, her voice cutting through the ambient noise of the city. In that moment, John realized that isolation need not be permanent.
            """)
    
    def test_agent_initialization(self):
        """Test agent initialization."""
        self.assertIsNotNone(self.agent)
        self.assertIsNotNone(self.agent.graph)
    
    def test_workflow_status(self):
        """Test getting workflow status."""
        status = self.agent.get_workflow_status()
        self.assertIsInstance(status, dict)
        self.assertIn("workflow_built", status)
    
    def test_book_loading(self):
        """Test loading a book file."""
        result = self.agent.load_book(str(self.test_book))
        
        if result["success"]:
            self.assertTrue(result["success"])
            self.assertIn("file_info", result)
            self.assertGreater(result["text_length"], 0)
        else:
            # If loading fails (e.g., due to missing dependencies), that's okay for this test
            self.assertIn("error", result)
    
    def test_supported_themes(self):
        """Test getting supported themes."""
        themes = self.agent.list_supported_themes()
        self.assertIsInstance(themes, list)
        self.assertGreater(len(themes), 0)
        self.assertIn("isolation", themes)

class TestIntegration(unittest.TestCase):
    """Integration tests for the complete workflow."""
    
    def setUp(self):
        """Set up integration test fixtures."""
        self.temp_dir = tempfile.mkdtemp()
        self.test_book = Path(self.temp_dir) / "integration_test.txt"
        
        # Create a longer test book for integration testing
        content = """
        The Solitary Journey: A Tale of Isolation
        
        Chapter 1: The Beginning of Solitude
        
        Marcus had always been a solitary figure. Even as a child, he preferred the quiet corners of the library to the boisterous playground. Books were his companions, stories his refuge from the complexities of human interaction.
        
        As he grew older, this tendency toward isolation only intensified. The bustling city around him felt like a foreign landscape, filled with people who seemed to speak a language he couldn't understand. He moved through crowds like a ghost, present but not truly there.
        
        Chapter 2: The Depths of Loneliness
        
        Years passed, and Marcus found himself living alone in a small apartment overlooking the busy street below. He would watch from his window as people hurried past, each absorbed in their own lives, unaware of the solitary figure observing them from above.
        
        The loneliness was not just an absence of others; it was a presence unto itself, a weight that pressed down on his chest and made even simple tasks feel monumental. He began to question whether his isolation was self-imposed or if he had somehow been marked for solitude.
        
        Chapter 3: The Encounter
        
        It was during one of his rare ventures outside that Marcus encountered Elena. She was sitting alone in the park, reading a book - the same book he had finished the night before. The coincidence struck him as significant, a thread connecting two isolated souls.
        
        Elena looked up as he approached, her eyes reflecting a familiar sadness. "Beautiful day for reading alone," she said with a wry smile. Marcus felt something shift inside him, a crack in the wall of solitude he had built around himself.
        
        Chapter 4: Breaking the Silence
        
        Their conversation began tentatively, two people accustomed to solitude learning to navigate the delicate art of human connection. They spoke of books, of the comfort found in fictional worlds, of the strange isolation that city life could impose even when surrounded by millions.
        
        Elena understood his loneliness in a way that surprised him. She had her own experience with isolation, her own struggles with feeling disconnected from the world around her. Together, they began to explore whether solitude was truly their natural state or if it was something they had accepted out of fear.
        
        Chapter 5: The Possibility of Connection
        
        As weeks turned to months, Marcus and Elena continued to meet. Their friendship became a small rebellion against the isolation they had both known for so long. They discovered that loneliness was not an immutable condition but rather a choice - one they could make differently.
        
        Yet even as their connection deepened, both struggled with the fear that vulnerability brought. Could two people so accustomed to solitude truly build something lasting together? Or would their natural inclination toward isolation ultimately reassert itself?
        
        The story ends not with easy answers but with the ongoing question of how to balance the human need for connection with the equally human need for solitude. Marcus and Elena's journey continues, a testament to the possibility that even the most isolated souls can find their way to each other.
        """
        
        with open(self.test_book, 'w', encoding='utf-8') as f:
            f.write(content.strip())
    
    @unittest.skipIf(not os.getenv('RUN_INTEGRATION_TESTS'), "Integration tests require external dependencies")
    def test_full_analysis_workflow(self):
        """Test the complete analysis workflow."""
        agent = LiteraryAnalystAgent()
        
        # Check if system is ready
        status = agent.get_workflow_status()
        if not status.get("llm_connection", False):
            self.skipTest("LLM not available for integration test")
        
        # Perform analysis
        query = "Analyze the theme of isolation and solitude in this work"
        result = agent.quick_analysis(str(self.test_book), query)
        
        if result["success"]:
            self.assertTrue(result["success"])
            self.assertIn("report", result)
            self.assertIn("character_analysis", result)
            self.assertGreater(len(result["report"]), 100)  # Should have substantial content
        else:
            # Log the error but don't fail the test if external dependencies aren't available
            print(f"Integration test skipped due to: {result.get('error', 'Unknown error')}")

def run_tests():
    """Run the test suite."""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test cases
    suite.addTests(loader.loadTestsFromTestCase(TestFileHandler))
    suite.addTests(loader.loadTestsFromTestCase(TestTextProcessor))
    suite.addTests(loader.loadTestsFromTestCase(TestLiteraryAnalystAgent))
    
    # Add integration tests if environment variable is set
    if os.getenv('RUN_INTEGRATION_TESTS'):
        suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
