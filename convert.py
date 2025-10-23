"""
Simple Usage Script for Arabic to AKN Converter
Quick start script with minimal configuration needed
"""

import os
import sys
from pathlib import Path
import vertexai
from langchain_google_vertexai import ChatVertexAI
from langchain_core.messages import HumanMessage

# ===================== CONFIGURATION =====================
class Config:
    """Configuration settings for the converter"""
    
    # Gemini API Settings
    PROJECT_ID = "authentic-bongo-475512-s8"  # Your GCP project ID
    REGION = "us-central1"                     # GCP region
    MODEL = "gemini-2.5-pro"                  # Gemini model to use
    TEMPERATURE = 0.0                         # Temperature for generation (0 = deterministic)
    MAX_TOKENS = 8192                         # Max output tokens per request
    
    # Chunking Settings
    MAX_CHUNK_SIZE = 3000                     # Maximum characters per chunk
    CHUNK_OVERLAP = 200                       # Overlap between chunks (for context)
    
    # Processing Settings
    MAX_RETRIES = 3                          # Max retries for API calls
    BATCH_SIZE = 5                           # Number of chunks to process in parallel
    
    # Output Settings
    SAVE_DEBUG_INFO = True                   # Save debug information
    VALIDATE_OUTPUT = True                   # Validate XML output
    ENHANCE_OUTPUT = False                   # Apply post-processing enhancements

# ===================== QUICK START FUNCTION =====================

def convert_arabic_to_akn(input_file: str, output_file: str = None):
    """
    Simple function to convert Arabic legal text to AKN XML
    
    Args:
        input_file: Path to the Arabic text file
        output_file: Optional output path (auto-generated if not provided)
    
    Returns:
        Path to the generated XML file
    """
    
    print(f"🚀 Starting conversion of: {input_file}")
    print("-" * 50)
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"❌ Error: Input file not found: {input_file}")
        return None
    
    # Import the converter (assuming it's in the same directory)
    try:
        from arabic_to_akn_converter import ArabicToAKNConverter
    except ImportError:
        print("❌ Error: Could not import converter. Make sure arabic_to_akn_converter.py is in the same directory.")
        return None
    
    # Initialize converter
    print("📦 Initializing converter...")
    converter = ArabicToAKNConverter()
    
    # Set output file name if not provided
    if not output_file:
        input_path = Path(input_file)
        output_file = f"{input_path.stem}_akn.xml"
    
    # Perform conversion
    print(f"🔄 Converting {input_file}...")
    print("   This may take a few minutes depending on file size...")
    
    try:
        result = converter.convert_file(input_file, output_file)
        print(f"✅ Success! XML saved to: {result}")
        
        # Optionally validate
        if Config.VALIDATE_OUTPUT:
            from akn_utilities import EnhancedAKNValidator
            validator = EnhancedAKNValidator()
            is_valid, issues = validator.validate_xml(result)
            
            if is_valid:
                print("✅ XML validation passed!")
            else:
                print(f"⚠️  XML has {len(issues)} validation issues")
                for issue in issues[:3]:  # Show first 3 issues
                    print(f"   - {issue}")
        
        return result
        
    except Exception as e:
        print(f"❌ Conversion failed: {str(e)}")
        return None

# ===================== BATCH CONVERSION =====================

def batch_convert_directory(input_dir: str, output_dir: str = None):
    """
    Convert all .txt files in a directory
    
    Args:
        input_dir: Directory containing Arabic text files
        output_dir: Output directory for XML files
    """
    
    print(f"📂 Batch converting files in: {input_dir}")
    print("-" * 50)
    
    # Check if directory exists
    if not os.path.exists(input_dir):
        print(f"❌ Error: Directory not found: {input_dir}")
        return
    
    # Set output directory
    if not output_dir:
        output_dir = f"{input_dir}_akn_output"
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Find all .txt files
    txt_files = list(Path(input_dir).glob("*.txt"))
    
    if not txt_files:
        print(f"❌ No .txt files found in {input_dir}")
        return
    
    print(f"📋 Found {len(txt_files)} files to convert")
    
    results = {
        'success': [],
        'failed': []
    }
    
    # Convert each file
    for i, txt_file in enumerate(txt_files, 1):
        print(f"\n[{i}/{len(txt_files)}] Converting: {txt_file.name}")
        
        output_file = os.path.join(output_dir, f"{txt_file.stem}_akn.xml")
        result = convert_arabic_to_akn(str(txt_file), output_file)
        
        if result:
            results['success'].append(txt_file.name)
        else:
            results['failed'].append(txt_file.name)
    
    # Print summary
    print("\n" + "=" * 50)
    print("📊 BATCH CONVERSION SUMMARY")
    print("=" * 50)
    print(f"✅ Successful: {len(results['success'])} files")
    print(f"❌ Failed: {len(results['failed'])} files")
    
    if results['failed']:
        print("\nFailed files:")
        for filename in results['failed']:
            print(f"  - {filename}")

# ===================== TEST CONNECTION =====================

def test_gemini_connection():
    """Test connection to Gemini API"""
    
    print("🔌 Testing Gemini API connection...")
    print("-" * 50)
    
    try:
        # Initialize Vertex AI
        vertexai.init(project=Config.PROJECT_ID, location=Config.REGION)
        
        # Create LLM
        llm = ChatVertexAI(
            model=Config.MODEL,
            temperature=Config.TEMPERATURE,
            max_output_tokens=100
        )
        
        # Test with simple prompt
        test_prompt = "Respond with 'Connection successful' in Arabic"
        result = llm.invoke([HumanMessage(content=test_prompt)])
        
        if result and result.content:
            print("✅ Gemini API connection successful!")
            print(f"   Response: {result.content}")
            return True
        else:
            print("❌ No response from Gemini API")
            return False
            
    except Exception as e:
        print(f"❌ Connection failed: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Check your PROJECT_ID and REGION in Config class")
        print("2. Ensure you have authenticated with GCP")
        print("3. Verify Vertex AI API is enabled in your project")
        return False

# ===================== MAIN SCRIPT =====================

def main():
    """Main entry point for the script"""
    
    print("""
╔══════════════════════════════════════════════════════════╗
║     Arabic Legal Text to Akoma Ntoso XML Converter      ║
║                   Powered by Gemini 2.5 Pro             ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python convert.py test                     - Test Gemini connection")
        print("  python convert.py <file.txt>               - Convert single file")
        print("  python convert.py <file.txt> <output.xml>  - Convert with custom output")
        print("  python convert.py batch <directory>        - Convert all files in directory")
        print("\nExamples:")
        print("  python convert.py family_law.txt")
        print("  python convert.py family_law.txt output/family_akn.xml")
        print("  python convert.py batch ./legal_texts")
        return
    
    command = sys.argv[1].lower()
    
    if command == "test":
        # Test connection
        test_gemini_connection()
        
    elif command == "batch":
        # Batch conversion
        if len(sys.argv) < 3:
            print("❌ Error: Please specify a directory for batch conversion")
            print("   Usage: python convert.py batch <directory>")
            return
        
        input_dir = sys.argv[2]
        output_dir = sys.argv[3] if len(sys.argv) > 3 else None
        batch_convert_directory(input_dir, output_dir)
        
    else:
        # Single file conversion
        input_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else None
        
        # First test connection
        print("🔌 Checking Gemini API connection...")
        if not test_gemini_connection():
            print("\n❌ Cannot proceed without API connection")
            return
        
        print()  # Empty line
        result = convert_arabic_to_akn(input_file, output_file)
        
        if result:
            print("\n" + "=" * 50)
            print("🎉 CONVERSION COMPLETE!")
            print("=" * 50)
            print(f"📄 Input:  {input_file}")
            print(f"📜 Output: {result}")
            print("\nNext steps:")
            print("1. Review the generated XML file")
            print("2. Validate against AKN schema if needed")
            print("3. Import into your legal information system")

if __name__ == "__main__":
    main()