# Arabic Legal Text to Akoma Ntoso (AKN) XML Converter

A sophisticated Python pipeline for converting Arabic legal documents to Akoma Ntoso XML format using Google's Gemini 2.5 Pro API.

## 🌟 Features

- **Intelligent Text Chunking**: Preserves legal document hierarchy (Books, Chapters, Sections, Articles)
- **Smart Article Detection**: Handles Arabic article numbering including مكرر (bis) variants
- **Metadata Extraction**: Automatically extracts document metadata (title, date, law number)
- **Batch Processing**: Convert multiple documents simultaneously
- **XML Validation**: Built-in validation against AKN standards
- **Post-Processing**: Enhanced XML with table of contents, cross-references, and semantic markup
- **Comprehensive Debug Logging**: Every prompt and response saved for troubleshooting
- **Robust Error Handling**: Retry logic and detailed error reporting

## 🔍 NEW: Enhanced Debug Logging

The converter now saves comprehensive debug information for every conversion session:

- **Every Prompt**: Complete prompts sent to Gemini API
- **Every Response**: Both raw and cleaned responses from the API
- **Error Details**: Full error logs with context and traceback
- **Session Analytics**: Processing statistics and failure analysis
- **Original Content**: Source text and chunk boundaries preserved

### Debug Directory Structure

```
akn_debug_logs/
└── 20241214_153045/           # Session timestamp
    ├── SUMMARY.txt             # Human-readable summary
    ├── session_log.json        # Detailed session data
    ├── original_text.txt       # Original input file
    ├── document_metadata.json  # Extracted metadata
    ├── chunks_info.json        # Chunking details
    ├── final_output.xml        # Final merged XML
    ├── prompts/                # All prompts sent
    │   ├── chunk_000_prompt.txt
    │   ├── chunk_001_prompt.txt
    │   └── ...
    ├── responses/              # All API responses
    │   ├── chunk_000_raw.txt
    │   ├── chunk_000_cleaned.xml
    │   ├── chunk_000_final.xml
    │   └── ...
    ├── errors/                 # Error logs
    │   ├── chunk_003_api_error.txt
    │   ├── chunk_005_parse_error.txt
    │   └── ...
    └── chunk_contents/         # Original chunk text
        ├── chunk_000_content.txt
        ├── chunk_001_content.txt
        └── ...
```

## 📋 Prerequisites

- Python 3.8+
- Google Cloud Platform account with Vertex AI enabled
- Gemini 2.5 Pro API access

## 🔧 Installation

1. **Install required packages:**
```bash
pip install vertexai langchain-google-vertexai --break-system-packages
```

2. **Set up Google Cloud authentication:**
```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

3. **Update configuration:**
Edit `convert.py` and update the `Config` class with your settings:
```python
PROJECT_ID = "your-gcp-project-id"
REGION = "us-central1"  # or your preferred region
```

## 🚀 Quick Start

### Simple Conversion

Convert a single Arabic legal text file:

```bash
python convert.py family_law.txt
```

This will create `family_law_akn.xml` in the same directory.

### Custom Output Path

```bash
python convert.py family_law.txt output/family_law_akn.xml
```

### Batch Processing

Convert all `.txt` files in a directory:

```bash
python convert.py batch ./legal_texts
```

### Test API Connection

Before converting, test your Gemini API connection:

```bash
python convert.py test
```

## 🔍 Debugging Failed Conversions

### Analyze Debug Logs

When chunks fail to process (showing as error sections in XML), analyze the debug logs:

```bash
# Analyze the latest session
python convert.py analyze-debug 20241214_153045

# Or use the standalone analyzer for more options
python debug_analyzer.py 20241214_153045
```

### Debug Analyzer Features

The `debug_analyzer.py` tool provides comprehensive analysis:

```bash
# List all debug sessions
python debug_analyzer.py --list

# Generate detailed report
python debug_analyzer.py 20241214_153045 --report

# Save report to file
python debug_analyzer.py 20241214_153045 --report-file analysis.txt

# Get details for specific chunk
python debug_analyzer.py 20241214_153045 --chunk 5

# Extract failed chunks for manual processing
python debug_analyzer.py 20241214_153045 --extract-failed
```

### Understanding Debug Output

When you see error sections in your XML like:

```xml
<section eId="error_chunk_0">
  <heading>خطأ في معالجة القطعة 0</heading>
  <content>
    <p>[Error processing chunk 0]</p>
    <note>Check debug logs at: akn_debug_logs/*/errors/chunk_000_*.txt</note>
  </content>
</section>
```

Follow these steps:

1. **Check the session summary**: `akn_debug_logs/[session_id]/SUMMARY.txt`
2. **Review the specific error**: `akn_debug_logs/[session_id]/errors/chunk_000_*.txt`
3. **Examine the prompt**: `akn_debug_logs/[session_id]/prompts/chunk_000_prompt.txt`
4. **Check the raw response**: `akn_debug_logs/[session_id]/responses/chunk_000_raw.txt`

### Common Issues and Solutions

| Issue | Debug Location | Solution |
|-------|---------------|----------|
| API Error | `errors/chunk_XXX_api_error.txt` | Check API credentials, quota |
| XML Parse Error | `errors/chunk_XXX_parse_error.txt` | Review response format, adjust prompts |
| Empty Response | Check `responses/chunk_XXX_raw.txt` | Verify API connectivity, retry |
| Timeout | Session log shows long response times | Reduce chunk size, increase timeout |

### Reprocessing Failed Chunks

To manually reprocess failed chunks:

1. Extract failed content:
```bash
python debug_analyzer.py [session_id] --extract-failed
```

2. Review extracted files in `failed_chunks_content/`

3. Adjust chunk size or prompts and retry conversion

## 📁 File Structure

```
arabic-to-akn-converter/
│
├── arabic_to_akn_converter.py  # Main converter module
├── akn_utilities.py            # Enhanced utilities and validators
├── convert.py                  # Simple command-line interface
├── debug_analyzer.py           # Debug log analysis tool
├── family_law.txt             # Example Arabic legal text
├── README.md                  # This file
└── akn_debug_logs/            # Debug logs directory (created on first run)
    └── [session_id]/          # Per-session debug data
```

## 🔍 Advanced Usage

### Using the Full API

```python
from arabic_to_akn_converter import ArabicToAKNConverter

# Initialize converter
converter = ArabicToAKNConverter()

# Convert file
output_path = converter.convert_file(
    input_path="family_law.txt",
    output_path="family_law_akn.xml"
)

print(f"Converted: {output_path}")
```

### Custom Chunking Strategy

```python
from akn_utilities import SmartChunkingStrategy

# Use semantic chunking for better results
chunks = SmartChunkingStrategy.chunk_by_semantic_units(
    text=legal_text,
    max_size=2500
)
```

### Post-Processing Enhancement

```python
from akn_utilities import AKNPostProcessor

# Enhance XML with additional features
processor = AKNPostProcessor()
enhanced_xml = processor.enhance_xml(
    xml_path="family_law_akn.xml",
    output_path="family_law_enhanced.xml"
)
```

### Validation

```python
from akn_utilities import EnhancedAKNValidator

# Validate generated XML
validator = EnhancedAKNValidator()
is_valid, issues = validator.validate_xml("family_law_akn.xml")

if is_valid:
    print("✅ Valid AKN XML")
else:
    print(f"⚠️ Validation issues: {issues}")
```

## 📊 How It Works

1. **Text Analysis**: The system analyzes the Arabic legal text to identify structural elements
2. **Intelligent Chunking**: Text is split into manageable chunks while preserving legal hierarchy
3. **Prompt Generation**: Each chunk gets a tailored prompt for optimal AKN extraction
4. **Gemini Processing**: Chunks are processed through Gemini 2.5 Pro for XML generation
5. **XML Merging**: Individual XML chunks are merged into a complete AKN document
6. **Validation**: Final XML is validated against AKN standards

## 🎯 Chunking Strategy

The intelligent chunking system preserves document structure:

- **Hierarchy Markers**: الكتاب (Book), الباب (Chapter), الفصل (Section), القسم (Subsection)
- **Article Patterns**: المادة followed by numbers, including مكرر variants
- **Status Indicators**: معدلة (modified), جديدة (new), ملغاة (repealed)

## 📝 Supported Document Features

- ✅ Hierarchical structure (Books, Chapters, Sections)
- ✅ Arabic article numbering
- ✅ Article status (modified, new, repealed)
- ✅ Cross-references between articles
- ✅ Lists and sub-items
- ✅ Definitions and legal terminology
- ✅ Dates (Hijri and Gregorian)

## 🔧 Configuration Options

Edit the `Config` class in `convert.py`:

```python
class Config:
    # API Settings
    PROJECT_ID = "your-project-id"
    REGION = "us-central1"
    MODEL = "gemini-2.5-pro"
    TEMPERATURE = 0.0  # 0 for deterministic output
    
    # Chunking Settings
    MAX_CHUNK_SIZE = 3000  # Characters per chunk
    CHUNK_OVERLAP = 200    # Overlap for context
    
    # Processing Settings
    MAX_RETRIES = 3        # API retry attempts
    BATCH_SIZE = 5         # Parallel chunk processing
```

## 📈 Performance Tips

1. **Optimal Chunk Size**: 2500-3500 characters works best for most documents
2. **Batch Processing**: Use batch mode for multiple files to save API calls
3. **Caching**: Results are automatically cached in debug files
4. **Validation**: Always validate output XML for production use

## 🐛 Troubleshooting

### Common Issues

1. **API Connection Failed**
   - Check your GCP project ID and region
   - Ensure Vertex AI API is enabled
   - Verify authentication: `gcloud auth list`

2. **XML Parsing Errors**
   - Check debug files in `*_debug.json`
   - Review chunk sizes (may need adjustment)
   - Validate input text encoding (UTF-8)

3. **Missing Articles**
   - Adjust `MAX_CHUNK_SIZE` if articles are being split
   - Check article detection patterns in logs

### Debug Mode

Enable detailed logging:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📄 Example Output

The converter generates standard Akoma Ntoso XML:

```xml
<akomaNtoso xmlns:akn="http://docs.oasis-open.org/legaldocml/ns/akn/3.0">
  <act>
    <meta>
      <identification>
        <FRBRWork>
          <FRBRuri value="/akn/dz/act/1984-06-09/family-code"/>
          <FRBRdate date="1984-06-09" name="enactment"/>
        </FRBRWork>
      </identification>
    </meta>
    <body>
      <book eId="book_1">
        <heading>الكتاب الأول</heading>
        <chapter eId="chapter_1">
          <heading>الباب الأول</heading>
          <article eId="article_1">
            <num>المادة الأولى</num>
            <paragraph>
              <content>
                <p>تخضع جميع العلاقات بين أفراد الأسرة لأحكام هذا القانون.</p>
              </content>
            </paragraph>
          </article>
        </chapter>
      </book>
    </body>
  </act>
</akomaNtoso>
```

## 📚 Resources

- [Akoma Ntoso Documentation](http://www.akomantoso.org/)
- [Vertex AI Documentation](https://cloud.google.com/vertex-ai/docs)
- [Gemini API Guide](https://ai.google.dev/gemini-api/docs)

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## 📜 License

This project is provided as-is for educational and research purposes.

## 💡 Tips for Best Results

1. **Clean Input**: Ensure your Arabic text is properly formatted with clear article numbers
2. **Consistent Structure**: Maintain consistent hierarchy markers throughout the document
3. **UTF-8 Encoding**: Save all text files in UTF-8 encoding
4. **Review Output**: Always review and validate generated XML before production use
5. **Iterative Refinement**: Adjust chunk sizes based on your specific document structure

## 🆘 Support

For issues or questions:
1. Check the troubleshooting section
2. Review debug logs in `akn_conversion.log`
3. Examine debug JSON files for chunk-level details

---

*Built with ❤️ for legal information systems and digital law initiatives*
