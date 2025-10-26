# 📚 Arabic to AKN Converter - Complete File Index

This document lists all the files in the Arabic to Akoma Ntoso converter system and their purposes.

## 🎯 Quick Navigation

- **Just want to convert?** Start with `QUICK_START.md`
- **Need the modular pipeline?** Read `PIPELINE_README.md`
- **Having issues?** Use `debug_analyzer.py`
- **Want examples?** Check `custom_converter_example.py`

## 📁 Complete File List

### 📘 Documentation Files

| File | Purpose |
|------|---------|
| `README.md` | Main documentation for the automated pipeline |
| `PIPELINE_README.md` | Documentation for the modular pipeline |
| `QUICK_START.md` | Quick start guide comparing both pipelines |
| `requirements.txt` | Python package dependencies |

### 🔧 Automated Pipeline (Original)

| File | Purpose | Usage |
|------|---------|-------|
| `arabic_to_akn_converter.py` | Core converter with enhanced logging | Main conversion engine |
| `convert.py` | Simple CLI interface | `python convert.py input.txt` |
| `akn_utilities.py` | Advanced utilities and validation | Batch processing, post-processing |
| `debug_analyzer.py` | Debug log analyzer | `python debug_analyzer.py [session_id]` |

**Key Features:**
- Fully automated conversion
- Comprehensive debug logging (every prompt/response saved)
- Session-based organization
- Detailed error tracking

### 🔨 Modular Pipeline (New)

| File | Purpose | Usage |
|------|---------|-------|
| `akn_pipeline.py` | Step-by-step pipeline | `python akn_pipeline.py [step] ...` |
| `pipeline_helper.py` | Helper utilities | `python pipeline_helper.py [command]` |
| `custom_converter_example.py` | Programmatic usage examples | Example code for integration |

**Pipeline Steps:**
1. `chunk` - Split text into manageable pieces
2. `prompts` - Generate prompts from chunks
3. `api` - Process through Gemini API
4. `merge` - Combine into final XML

**Helper Commands:**
- `status` - Check pipeline progress
- `retry-failed` - Retry failed API calls
- `validate` - Check XML validity
- `export-manual` - Export for manual processing

## 🔄 Workflow Comparison

### Automated Pipeline Workflow
```
input.txt → [Automatic Processing] → output.xml
                    ↓
            📁 akn_debug_logs/
                [session_id]/
                  ├── prompts/
                  ├── responses/
                  ├── errors/
                  └── SUMMARY.txt
```

### Modular Pipeline Workflow
```
input.txt → chunk/ → prompts/ → responses/ → output.xml
              ↓         ↓           ↓
          [REVIEW]  [EDIT]     [FIX/RETRY]
```

## 🎯 Use Case Guide

| Scenario | Use This File | Command |
|----------|---------------|---------|
| Quick conversion | `convert.py` | `python convert.py input.txt` |
| Step-by-step control | `akn_pipeline.py` | `python akn_pipeline.py chunk input.txt ./chunks` |
| Debug failed conversion | `debug_analyzer.py` | `python debug_analyzer.py [session_id] --report` |
| Check pipeline status | `pipeline_helper.py` | `python pipeline_helper.py status` |
| Retry failed chunks | `pipeline_helper.py` | `python pipeline_helper.py retry-failed` |
| Batch processing | `convert.py` | `python convert.py batch ./texts/` |
| Custom integration | `custom_converter_example.py` | See examples in file |
| Manual processing | `pipeline_helper.py` | `python pipeline_helper.py export-manual` |

## 📊 Feature Matrix

| Feature | Automated Pipeline | Modular Pipeline |
|---------|-------------------|------------------|
| **Files** | convert.py, arabic_to_akn_converter.py | akn_pipeline.py, pipeline_helper.py |
| **Speed** | Fast (one command) | Slower (multiple steps) |
| **Control** | Limited | Full control at each step |
| **Debug Info** | Comprehensive logs | Step-by-step files |
| **Edit Capability** | After completion | During process |
| **Resume** | From session logs | From any step |
| **Manual Mix** | Not supported | Fully supported |
| **Best For** | Production runs | Development/QA |

## 🚀 Getting Started Commands

### First Time Setup
```bash
# Install dependencies
pip install -r requirements.txt --break-system-packages

# Configure Google Cloud
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID

# Test installation
python convert.py test
python pipeline_helper.py test
```

### Automated Conversion
```bash
# Simple
python convert.py family_law.txt

# With debugging
python convert.py family_law.txt
python debug_analyzer.py --list
python debug_analyzer.py [session_id] --report
```

### Modular Conversion
```bash
# All at once
python akn_pipeline.py all family_law.txt output.xml --project-id YOUR_PROJECT

# Step by step
python akn_pipeline.py chunk family_law.txt ./work/chunks
python akn_pipeline.py prompts ./work/chunks ./work/prompts
python akn_pipeline.py api ./work/prompts ./work/responses --project-id YOUR_PROJECT
python akn_pipeline.py merge ./work/responses output.xml

# Check status
python pipeline_helper.py status --work-dir ./work
```

## 💡 Tips

1. **Start with the modular pipeline** to understand your document structure
2. **Use the automated pipeline** for production once you know what works
3. **Keep debug logs** until you're satisfied with results
4. **Review first few chunks** before processing entire documents
5. **Use dry-run mode** to test without API costs

## 📝 Configuration

Both pipelines use the same configuration:

```python
# In convert.py or custom code
PROJECT_ID = "your-gcp-project-id"
REGION = "us-central1"
MAX_CHUNK_SIZE = 3000  # Characters per chunk
```

## 🔍 Debugging Guide

| Issue | Tool to Use | Command |
|-------|-------------|---------|
| Chunks too large/small | akn_pipeline.py | Re-run with different `--max-size` |
| Bad prompts | pipeline_helper.py | `edit-prompt [num]` |
| API failures | debug_analyzer.py | `--extract-failed` |
| Invalid XML | pipeline_helper.py | `validate` |
| Missing responses | pipeline_helper.py | `retry-failed` |

## 📚 Advanced Usage

For advanced use cases, see:
- `custom_converter_example.py` - Integration examples
- `akn_utilities.py` - Post-processing and validation
- Class documentation in each file

## 🆘 Support

1. Read `QUICK_START.md` for overview
2. Check relevant README for your pipeline
3. Use status/validation commands
4. Review debug logs or step outputs
5. Check example code

---

*All files are designed to work together - mix and match features as needed!*