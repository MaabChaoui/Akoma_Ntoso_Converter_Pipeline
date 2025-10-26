# Quick Start Guide - Arabic to Akoma Ntoso Converter

You now have **TWO powerful pipeline systems** for converting Arabic legal texts to Akoma Ntoso XML:

1. **Automated Pipeline** - Original fully automated system with comprehensive debugging
2. **Modular Pipeline** - New step-by-step system with manual checkpoints

Choose based on your needs!

## 🎯 Which Pipeline Should You Use?

| Use Case | Recommended Pipeline |
|----------|---------------------|
| Quick conversion, trust the AI | **Automated Pipeline** |
| Need to review/edit at each step | **Modular Pipeline** |
| Want to fix specific chunks | **Modular Pipeline** |
| Processing many documents | **Automated Pipeline** |
| First time with a document type | **Modular Pipeline** |
| Need detailed debug logs | **Automated Pipeline** |
| Want to mix manual + AI processing | **Modular Pipeline** |

## 🚀 Option 1: Automated Pipeline (Original)

### Quick Convert

```bash
# Simple conversion
python convert.py family_law.txt

# With custom output
python convert.py family_law.txt output/family_law.xml

# Batch processing
python convert.py batch ./legal_texts/
```

### If Something Goes Wrong

```bash
# Analyze debug logs
python convert.py analyze-debug 20241214_153045

# Or use detailed analyzer
python debug_analyzer.py 20241214_153045 --report
```

### Features
✅ Fully automated  
✅ Comprehensive debug logs  
✅ Every prompt/response saved  
✅ Detailed error tracking  
✅ Session-based organization  

### Directory Structure
```
akn_debug_logs/
└── 20241214_153045/        # Session ID
    ├── prompts/            # Every prompt sent
    ├── responses/          # Every response received
    ├── errors/             # Detailed error logs
    └── SUMMARY.txt         # Human-readable summary
```

## 🚀 Option 2: Modular Pipeline (New)

### Step-by-Step Control

```bash
# Step 1: Chunk your text
python akn_pipeline.py chunk family_law.txt ./work/chunks

# Step 2: Generate prompts (REVIEW & EDIT HERE!)
python akn_pipeline.py prompts ./work/chunks ./work/prompts

# Step 3: Call API
python akn_pipeline.py api ./work/prompts ./work/responses \
    --project-id YOUR_PROJECT

# Step 4: Merge into final XML
python akn_pipeline.py merge ./work/responses family_law.xml
```

### Or Run All at Once

```bash
python akn_pipeline.py all family_law.txt output.xml \
    --project-id YOUR_PROJECT \
    --work-dir ./work
```

### Check Status Anytime

```bash
python pipeline_helper.py status --work-dir ./work
```

### Features
✅ Full control at each step  
✅ Edit prompts before sending  
✅ Fix responses before merging  
✅ Resume from any step  
✅ Mix manual and automated processing  

### Directory Structure
```
work/
├── chunks/         # Step 1 output
├── prompts/        # Step 2 output (EDITABLE!)
├── responses/      # Step 3 output (EDITABLE!)
└── final.xml       # Step 4 output
```

## 🔄 Combining Both Approaches

You can use BOTH pipelines together:

1. **First attempt**: Use modular pipeline to understand your document
2. **Refine prompts**: Edit prompts based on what works
3. **Production runs**: Use automated pipeline with refined approach
4. **Debug issues**: Use debug_analyzer from automated pipeline

## 📋 Installation (Same for Both)

```bash
# Install dependencies
pip install -r requirements.txt --break-system-packages

# Configure Google Cloud
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

## 🧪 Test Everything Works

```bash
# Test automated pipeline
python convert.py test

# Test modular pipeline
python pipeline_helper.py test
```

## 💡 Pro Tips

### For Automated Pipeline
1. Use `analyze-debug` immediately when you see errors
2. Check `SUMMARY.txt` for quick overview
3. Look at `errors/` directory for specific issues

### For Modular Pipeline
1. Always run `status` to see where you are
2. Edit prompts in `work/prompts/` for better results
3. Use `validate` before merging
4. Keep multiple work directories for experiments

## 🔧 Common Scenarios

### Scenario 1: "I want the fastest result"
```bash
python convert.py family_law.txt
```

### Scenario 2: "I need perfect quality"
```bash
# Use modular pipeline with review
python akn_pipeline.py chunk family_law.txt ./work/chunks
# Review chunks...
python akn_pipeline.py prompts ./work/chunks ./work/prompts
# Edit prompts for better quality...
python akn_pipeline.py api ./work/prompts ./work/responses --project-id YOUR_PROJECT
# Fix any bad responses...
python akn_pipeline.py merge ./work/responses perfect_output.xml
```

### Scenario 3: "Some chunks failed"

**Automated Pipeline:**
```bash
python debug_analyzer.py 20241214_153045 --extract-failed
# Fix the failed chunks manually
```

**Modular Pipeline:**
```bash
python pipeline_helper.py retry-failed --work-dir ./work --project-id YOUR_PROJECT
```

### Scenario 4: "I want to process manually"
```bash
# Generate prompts only
python akn_pipeline.py chunk family_law.txt ./work/chunks
python akn_pipeline.py prompts ./work/chunks ./work/prompts

# Export for manual processing
python pipeline_helper.py export-manual --work-dir ./work

# Process manually, then merge
python akn_pipeline.py merge ./manual_processing/responses output.xml
```

## 📊 Decision Matrix

| Criterion | Automated | Modular |
|-----------|-----------|---------|
| Speed | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Control | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| Debug Info | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Flexibility | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| Ease of Use | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Error Recovery | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |

## 🆘 Getting Help

1. **Check status first:**
   - Automated: `python debug_analyzer.py --list`
   - Modular: `python pipeline_helper.py status`

2. **Read the logs:**
   - Automated: Check `akn_debug_logs/[session]/SUMMARY.txt`
   - Modular: Check `work/*/README.txt` files

3. **Validate your output:**
   - Automated: Built-in validation
   - Modular: `python pipeline_helper.py validate`

## 🎉 You're Ready!

Pick your pipeline and start converting:

- **Want it simple?** → `python convert.py your_file.txt`
- **Want control?** → Start with `python akn_pipeline.py chunk your_file.txt ./work/chunks`

Both pipelines produce the same Akoma Ntoso XML output - choose based on your workflow preference!

---

*Happy Converting! 🚀*