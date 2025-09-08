"""Example usage of the Literary Analyst Agent."""

from pathlib import Path
import sys

# Add the src directory to the Python path
sys.path.append(str(Path(__file__).parent.parent / "src"))

from agents.literary_analyst import LiteraryAnalystAgent

def main():
    """Example usage of the Literary Analyst Agent."""
    
    # Initialize the agent
    print("Initializing Literary Analyst Agent...")
    agent = LiteraryAnalystAgent()
    
    # Check system status
    print("\nChecking system status...")
    status = agent.get_workflow_status()
    for key, value in status.items():
        print(f"  {key}: {value}")
    
    # Example file path (you'll need to provide your own book file)
    book_file = "path/to/your/book.txt"  # Replace with actual file path
    
    # Check if file exists
    if not Path(book_file).exists():
        print(f"\nExample book file not found: {book_file}")
        print("Please provide a valid book file path.")
        
        # Create a sample text file for demonstration
        sample_text = """
        Chapter 1: The Beginning
        
        In the depths of winter, I finally learned that within me there lay an invincible summer.
        The protagonist felt a profound sense of isolation as he walked through the empty streets.
        The cold wind whispered of loneliness and solitude.
        
        John struggled with his identity, questioning who he really was beneath the masks he wore.
        The city around him seemed indifferent to his inner turmoil.
        
        Chapter 2: The Journey
        
        As John ventured further into the wilderness, the theme of man versus nature became apparent.
        He found himself alone with his thoughts, confronting the isolation he had long avoided.
        The vast landscape mirrored his internal emptiness.
        
        Sarah, his companion in memory, had always understood his need for solitude.
        But now, truly alone, he questioned whether isolation was freedom or imprisonment.
        """
        
        sample_file = Path("sample_book.txt")
        with open(sample_file, 'w') as f:
            f.write(sample_text.strip())
        
        print(f"Created sample book file: {sample_file}")
        book_file = str(sample_file)
    
    # Example analysis
    query = "Analyze the theme of isolation and loneliness in this work"
    
    print(f"\nPerforming analysis...")
    print(f"File: {book_file}")
    print(f"Query: {query}")
    
    result = agent.quick_analysis(book_file, query)
    
    if result["success"]:
        print("\n" + "="*50)
        print("ANALYSIS COMPLETED SUCCESSFULLY")
        print("="*50)
        
        print(f"\nFile Info:")
        print(f"  Name: {result['file_info']['name']}")
        print(f"  Size: {result['file_info']['size_mb']} MB")
        
        print(f"\nAnalysis Results:")
        print(f"  Characters analyzed: {len(result['character_analysis'])}")
        print(f"  Passages retrieved: {result['retrieved_passages_count']}")
        print(f"  Chunks created: {result['chunks_created']}")
        print(f"  Analysis time: {result['metadata'].get('analysis_time_seconds', 0):.2f} seconds")
        
        print(f"\nCharacters found:")
        for character in result['character_analysis'].keys():
            print(f"  - {character}")
        
        # Display the report
        print("\n" + "="*50)
        print("FULL ANALYSIS REPORT")
        print("="*50)
        print(result["report"])
        
        # Save the report
        output_file = Path(f"{Path(book_file).stem}_analysis.md")
        agent.save_report(result, str(output_file))
        print(f"\nReport saved to: {output_file}")
        
    else:
        print("\n" + "="*50)
        print("ANALYSIS FAILED")
        print("="*50)
        print(f"Error: {result['error']}")
    
    # Example of different theme analysis
    print("\n" + "="*50)
    print("SUPPORTED THEMES")
    print("="*50)
    themes = agent.list_supported_themes()
    for theme in themes:
        print(f"  - {theme}")

if __name__ == "__main__":
    main()
