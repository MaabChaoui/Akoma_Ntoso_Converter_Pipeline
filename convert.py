"""
Simple Usage Script for Arabic to AKN Converter
Quick start script with minimal configuration needed
"""

import os
import sys
import json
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

def convert_arabic_to_akn(input_file: str, output_file: str = None, debug_dir: str = None):
    """
    Simple function to convert Arabic legal text to AKN XML
    
    Args:
        input_file: Path to the Arabic text file
        output_file: Optional output path (auto-generated if not provided)
        debug_dir: Optional directory for debug logs (default: akn_debug_logs)
    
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
    
    # Initialize converter with debug directory
    print("📦 Initializing converter...")
    converter = ArabicToAKNConverter(debug_dir=debug_dir)
    
    # Set output file name if not provided
    if not output_file:
        input_path = Path(input_file)
        output_file = f"{input_path.stem}_akn.xml"
    
    # Perform conversion
    print(f"🔄 Converting {input_file}...")
    print("   This may take a few minutes depending on file size...")
    print(f"📁 Debug logs will be saved to: {converter.processor.session_dir}")
    print()
    
    try:
        result = converter.convert_file(input_file, output_file)
        print(f"✅ Success! XML saved to: {result}")
        
        # Show debug information location
        print(f"\n📂 Debug Information:")
        print(f"   Session ID: {converter.processor.session_id}")
        print(f"   Debug directory: {converter.processor.session_dir}")
        print(f"   - Prompts: {converter.processor.prompts_dir}")
        print(f"   - Responses: {converter.processor.responses_dir}")
        print(f"   - Errors: {converter.processor.errors_dir}")
        print(f"   - Summary: {converter.processor.session_dir}/SUMMARY.txt")
        
        # Check for errors
        session_log_path = converter.processor.session_log_path
        if os.path.exists(session_log_path):
            with open(session_log_path, 'r', encoding='utf-8') as f:
                session_data = json.load(f)
                stats = session_data.get('statistics', {})
                
                if stats.get('failed', 0) > 0:
                    print(f"\n⚠️  Warning: {stats['failed']} chunks failed to process")
                    print(f"   Check error details in: {converter.processor.errors_dir}")
        
        # Optionally validate
        if Config.VALIDATE_OUTPUT:
            from akn_utilities import EnhancedAKNValidator
            validator = EnhancedAKNValidator()
            is_valid, issues = validator.validate_xml(result)
            
            if is_valid:
                print("\n✅ XML validation passed!")
            else:
                print(f"\n⚠️  XML has {len(issues)} validation issues")
                for issue in issues[:3]:  # Show first 3 issues
                    print(f"   - {issue}")
        
        return result
        
    except Exception as e:
        print(f"❌ Conversion failed: {str(e)}")
        print(f"   Check error logs in: {converter.processor.errors_dir if hasattr(converter, 'processor') else 'akn_debug_logs'}")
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

def analyze_debug_session(session_id: str):
    """
    Analyze debug logs from a conversion session
    
    Args:
        session_id: Session ID or path to session directory
    """
    
    print(f"🔍 Analyzing debug session: {session_id}")
    print("-" * 50)
    
    # Find session directory
    if os.path.isdir(session_id):
        session_dir = Path(session_id)
    else:
        session_dir = Path("akn_debug_logs") / session_id
    
    if not session_dir.exists():
        print(f"❌ Session directory not found: {session_dir}")
        return
    
    print(f"📂 Session directory: {session_dir}")
    
    # Read session log
    session_log_path = session_dir / "session_log.json"
    if not session_log_path.exists():
        print("❌ Session log not found")
        return
    
    with open(session_log_path, 'r', encoding='utf-8') as f:
        session_data = json.load(f)
    
    # Display session info
    print("\n📊 SESSION OVERVIEW")
    print("=" * 50)
    print(f"Session ID: {session_data['session_id']}")
    print(f"Start time: {session_data['start_time']}")
    print(f"Model: {session_data.get('model', 'gemini-2.5-pro')}")
    
    stats = session_data.get('statistics', {})
    total = stats.get('total_chunks', 0)
    success = stats.get('successful', 0)
    partial = stats.get('partial_success', 0)
    failed = stats.get('failed', 0)
    
    print(f"\n📈 PROCESSING STATISTICS")
    print("-" * 40)
    print(f"Total chunks: {total}")
    print(f"✅ Successful: {success} ({success/total*100:.1f}%)" if total > 0 else "✅ Successful: 0")
    print(f"⚠️  Partial success: {partial}")
    print(f"❌ Failed: {failed}")
    
    # Analyze failed chunks
    if failed > 0:
        print(f"\n❌ FAILED CHUNKS ANALYSIS")
        print("-" * 40)
        
        for chunk_info in session_data.get('chunks_processed', []):
            if chunk_info['final_status'] == 'failed':
                chunk_idx = chunk_info['chunk_index']
                print(f"\nChunk {chunk_idx}:")
                print(f"  Type: {chunk_info['chunk_type']}")
                print(f"  Lines: {chunk_info['lines']}")
                
                # Show error from last attempt
                if chunk_info.get('attempts'):
                    last_attempt = chunk_info['attempts'][-1]
                    print(f"  Last error: {last_attempt.get('error', 'Unknown error')}")
                
                # Check for error files
                errors_dir = session_dir / "errors"
                error_files = list(errors_dir.glob(f"chunk_{chunk_idx:03d}_*.txt"))
                if error_files:
                    print(f"  Error files: {len(error_files)} file(s)")
                    for ef in error_files[:2]:  # Show first 2
                        print(f"    - {ef.name}")
    
    # Analyze partial success chunks
    if partial > 0:
        print(f"\n⚠️  PARTIAL SUCCESS CHUNKS")
        print("-" * 40)
        
        for chunk_info in session_data.get('chunks_processed', []):
            if chunk_info['final_status'] == 'partial_success':
                chunk_idx = chunk_info['chunk_index']
                print(f"\nChunk {chunk_idx}:")
                print(f"  Type: {chunk_info['chunk_type']}")
                print(f"  Note: XML parsing failed but response was saved")
    
    # Show file locations
    print(f"\n📁 DEBUG FILES")
    print("-" * 40)
    print(f"Original text: {session_dir}/original_text.txt")
    print(f"Metadata: {session_dir}/document_metadata.json")
    print(f"Chunks info: {session_dir}/chunks_info.json")
    print(f"Summary: {session_dir}/SUMMARY.txt")
    print(f"\nPrompts directory: {session_dir}/prompts/")
    print(f"Responses directory: {session_dir}/responses/")
    print(f"Errors directory: {session_dir}/errors/")
    
    # Count files
    prompts_count = len(list((session_dir / "prompts").glob("*.txt")))
    responses_count = len(list((session_dir / "responses").glob("*.xml"))) + \
                     len(list((session_dir / "responses").glob("*.txt")))
    errors_count = len(list((session_dir / "errors").glob("*.txt")))
    
    print(f"\n📊 FILE COUNTS")
    print("-" * 40)
    print(f"Prompts saved: {prompts_count}")
    print(f"Responses saved: {responses_count}")
    print(f"Error logs: {errors_count}")
    
    # Suggest next steps
    if failed > 0 or partial > 0:
        print(f"\n💡 TROUBLESHOOTING TIPS")
        print("-" * 40)
        
        if failed > 0:
            print("For failed chunks:")
            print("1. Check error files in errors/ directory")
            print("2. Review prompts in prompts/ directory")
            print("3. Try with smaller chunk size (reduce MAX_CHUNK_SIZE)")
            print("4. Check API quota and rate limits")
        
        if partial > 0:
            print("\nFor partial success chunks:")
            print("1. Check raw responses in responses/*_raw.txt")
            print("2. XML may have formatting issues - manual fix possible")
            print("3. Try regenerating specific chunks")
    
    print("\n" + "=" * 50)
    print("Analysis complete!")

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
        print("  python convert.py analyze-debug <session>  - Analyze debug logs from a session")
        print("\nExamples:")
        print("  python convert.py family_law.txt")
        print("  python convert.py family_law.txt output/family_akn.xml")
        print("  python convert.py batch ./legal_texts")
        print("  python convert.py analyze-debug 20241214_153045")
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
        
    elif command == "analyze-debug":
        # Analyze debug logs
        if len(sys.argv) < 3:
            print("❌ Error: Please specify a session ID or directory")
            print("   Usage: python convert.py analyze-debug <session_id>")
            # List available sessions
            debug_root = Path("akn_debug_logs")
            if debug_root.exists():
                sessions = sorted([d.name for d in debug_root.iterdir() if d.is_dir()])
                if sessions:
                    print("\nAvailable sessions:")
                    for session in sessions[-10:]:  # Show last 10
                        print(f"  - {session}")
            return
        
        session_id = sys.argv[2]
        analyze_debug_session(session_id)
        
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
            print("\nTo analyze debug logs, run:")
            print(f"  python convert.py analyze-debug <session_id>")

if __name__ == "__main__":
    main()
