# Modular AKN Pipeline - Step-by-Step Arabic to Akoma Ntoso Conversion

A flexible, modular pipeline that converts Arabic legal texts to Akoma Ntoso XML format with full control at each step. This system allows you to inspect, modify, and optimize each stage of the conversion process.

## 🎯 Key Features

- **Modular Design**: Run each step independently
- **Manual Checkpoints**: Review and edit at each stage
- **Flexible Processing**: Mix automated and manual processing
- **Error Recovery**: Retry failed steps without starting over
- **Full Transparency**: All intermediate files accessible and editable

## 📦 Pipeline Components

### 1. **akn_pipeline.py** - Main Pipeline Script
The core pipeline with four independent steps:
- `chunk` - Split text into manageable pieces
- `prompts` - Generate prompts from chunks
- `api` - Process prompts through Gemini API
- `merge` - Combine responses into final XML

### 2. **pipeline_helper.py** - Helper Utilities
Convenience functions for pipeline management:
- `status` - Check pipeline progress
- `retry-failed` - Retry failed API calls
- `validate` - Check XML response quality
- `export-manual` - Export for manual processing
- `cleanup` - Clean up work files

## 🚀 Quick Start

### Option 1: Run Complete Pipeline (Automated)

```bash
python akn_pipeline.py all family_law.txt output.xml \
    --project-id YOUR_PROJECT \
    --work-dir ./my_work
```

### Option 2: Step-by-Step (With Manual Control)

```bash
# Step 1: Chunk the text
python akn_pipeline.py chunk family_law.txt ./work/chunks --max-size 3000

# Review chunks in ./work/chunks/
# Edit if needed...

# Step 2: Generate prompts
python akn_pipeline.py prompts ./work/chunks ./work/prompts

# Review/edit prompts in ./work/prompts/
# Customize prompts for better results...

# Step 3: Process through API
python akn_pipeline.py api ./work/prompts ./work/responses \
    --project-id YOUR_PROJECT

# Review responses in ./work/responses/
# Fix any malformed XML...

# Step 4: Merge into final XML
python akn_pipeline.py merge ./work/responses final_output.xml
```

## 📖 Detailed Usage Guide

### Step 1: Chunking

Split your Arabic legal text into manageable chunks while preserving structure:

```bash
python akn_pipeline.py chunk input.txt ./chunks --max-size 3000
```

**Options:**
- `--max-size` - Maximum characters per chunk (default: 3000)

**Output:**
```
chunks/
├── original.txt           # Copy of input file
├── chunk_000.txt         # Text content of chunk 0
├── chunk_000_meta.json   # Metadata (type, articles, hierarchy)
├── chunk_001.txt
├── chunk_001_meta.json
├── ...
├── chunking_summary.json # Overall statistics
└── README.txt           # Instructions for next step
```

**What you can do:**
- Review chunk boundaries
- Merge chunks that were split incorrectly
- Split chunks that are too large
- Edit chunk metadata

### Step 2: Prompt Generation

Generate prompts for each chunk:

```bash
python akn_pipeline.py prompts ./chunks ./prompts
```

**Options:**
- `--metadata` - Custom metadata JSON file

**Output:**
```
prompts/
├── prompt_000.txt         # Prompt for chunk 0
├── prompt_000_meta.json   # Prompt metadata
├── prompt_001.txt
├── prompt_001_meta.json
├── ...
├── document_metadata.json # Document-level metadata
├── prompts_summary.json  # Overall statistics
└── README.txt
```

**What you can do:**
- Customize prompts for specific chunks
- Add context or instructions
- Fix metadata extraction
- Remove unnecessary prompts

### Step 3: API Processing

Send prompts to Gemini API:

```bash
python akn_pipeline.py api ./prompts ./responses \
    --project-id YOUR_PROJECT \
    --region us-central1 \
    --retry 3
```

**Options:**
- `--project-id` - Your Google Cloud project
- `--region` - GCP region (default: us-central1)
- `--retry` - Retry count per prompt (default: 3)
- `--dry-run` - Test without API calls

**Output:**
```
responses/
├── response_000.xml       # XML response for prompt 0
├── response_000_meta.json # Response metadata
├── response_001.xml
├── response_001_meta.json
├── ...
├── error_005.json        # Error details for failed prompts
├── api_summary.json      # Overall statistics
└── README.txt
```

**What you can do:**
- Review XML responses
- Fix malformed XML manually
- Retry failed prompts
- Replace with manually processed responses

### Step 4: Merging

Combine all responses into final Akoma Ntoso XML:

```bash
python akn_pipeline.py merge ./responses output.xml
```

**Options:**
- `--metadata` - Custom metadata JSON file

**Output:**
- `output.xml` - Final Akoma Ntoso XML
- `merge_summary.json` - Merge statistics

## 🛠️ Helper Utilities

### Check Pipeline Status

```bash
python pipeline_helper.py status --work-dir ./work
```

Shows which steps are completed and suggests next action.

### Retry Failed API Calls

```bash
python pipeline_helper.py retry-failed \
    --work-dir ./work \
    --project-id YOUR_PROJECT
```

Retries only the failed prompts without reprocessing successful ones.

### Validate Responses

```bash
python pipeline_helper.py validate --work-dir ./work
```

Checks all XML responses for validity and reports issues.

### Export for Manual Processing

```bash
python pipeline_helper.py export-manual \
    --work-dir ./work \
    --export-dir ./manual
```

Exports prompts with response templates for processing outside the pipeline.

### Edit Specific Prompt

```bash
python pipeline_helper.py edit-prompt 5 --work-dir ./work
```

Opens a specific prompt in your system editor for editing.

### Clean Up Work Files

```bash
# Keep only summaries
python pipeline_helper.py cleanup --work-dir ./work

# Remove everything
python pipeline_helper.py cleanup --work-dir ./work --full
```

## 📊 Work Directory Structure

After running all steps, your work directory will look like:

```
work/
├── chunks/
│   ├── chunk_*.txt
│   ├── chunk_*_meta.json
│   └── chunking_summary.json
├── prompts/
│   ├── prompt_*.txt
│   ├── prompt_*_meta.json
│   └── prompts_summary.json
├── responses/
│   ├── response_*.xml
│   ├── response_*_meta.json
│   └── api_summary.json
└── final_output.xml
```

## 🔄 Common Workflows

### Workflow 1: Fully Automated

```bash
python akn_pipeline.py all input.txt output.xml --project-id YOUR_PROJECT
```

### Workflow 2: Review at Each Step

```bash
# Chunk
python akn_pipeline.py chunk input.txt ./work/chunks
# Review chunks...

# Generate prompts
python akn_pipeline.py prompts ./work/chunks ./work/prompts
# Review/edit prompts...

# Process
python akn_pipeline.py api ./work/prompts ./work/responses --project-id YOUR_PROJECT
# Review responses...

# Merge
python akn_pipeline.py merge ./work/responses output.xml
```

### Workflow 3: Hybrid Manual/Automated

```bash
# Automated chunking and prompt generation
python akn_pipeline.py chunk input.txt ./work/chunks
python akn_pipeline.py prompts ./work/chunks ./work/prompts

# Export for manual processing
python pipeline_helper.py export-manual --work-dir ./work

# Process some prompts manually, some with API...
# Copy manual responses back to ./work/responses/

# Merge everything
python akn_pipeline.py merge ./work/responses output.xml
```

### Workflow 4: Recovery from Partial Failure

```bash
# Check what failed
python pipeline_helper.py status --work-dir ./work

# Retry failed prompts
python pipeline_helper.py retry-failed --work-dir ./work --project-id YOUR_PROJECT

# Or fix manually
python pipeline_helper.py edit-prompt 5 --work-dir ./work

# Continue with merge
python akn_pipeline.py merge ./work/responses output.xml
```

## 🐛 Troubleshooting

### Issue: Some chunks are too large/small

**Solution:** Adjust `--max-size` parameter or manually edit chunks:
```bash
# Re-chunk with different size
python akn_pipeline.py chunk input.txt ./work/chunks_v2 --max-size 2500
```

### Issue: API calls failing

**Solution:** Check credentials and try dry run:
```bash
# Test without API
python akn_pipeline.py api ./work/prompts ./work/test --dry-run

# Check specific prompt
cat ./work/prompts/prompt_005.txt

# Retry with higher timeout
python akn_pipeline.py api ./work/prompts ./work/responses --retry 5



```

### Issue: Invalid XML in responses

**Solution:** Validate and fix:
```bash
# Check which responses are invalid
python pipeline_helper.py validate --work-dir ./work

# Edit problematic response
nano ./work/responses/response_005.xml

# Or regenerate specific prompt
python pipeline_helper.py retry-failed --work-dir ./work
```

### Issue: Merge creating error sections

**Solution:** This happens when responses are missing or invalid:
```bash
# Check what's missing
python pipeline_helper.py status --work-dir ./work

# Fix missing responses
python pipeline_helper.py retry-failed --work-dir ./work --project-id YOUR_PROJECT

# Or create manual responses for missing chunks
```

## 💡 Best Practices

1. **Start with smaller chunks** (2000-2500 chars) for complex legal texts
2. **Review the first few prompts** before processing all
3. **Use dry-run** to test the pipeline without API costs
4. **Keep work directories** for different versions/attempts
5. **Validate responses** before merging
6. **Save your work directory** until you're satisfied with the output

## 🔧 Requirements

```bash
pip install vertexai langchain-google-vertexai langchain-core --break-system-packages
```

## 📝 Configuration

Set up Google Cloud credentials:
```bash
gcloud auth application-default login
gcloud config set project YOUR_PROJECT_ID
```

## 🎯 Quick Test

Run a quick test to verify everything works:
```bash
python pipeline_helper.py test
```

This runs a mini pipeline with sample text in dry-run mode.

## 📚 Advanced Features

### Custom Metadata

Create a metadata file for better document processing:
```json
{
  "doc_type": "قانون",
  "title": "قانون الأسرة",
  "date": "1984-06-09",
  "number": "84-11",
  "uri": "/akn/dz/act/1984-06-09/family-code"
}
```

Use with: `--metadata metadata.json`

### Parallel Processing

For large documents, split work across multiple sessions:
```bash
# Process chunks 0-50 in one session
# Process chunks 51-100 in another
# Merge all responses together
```

### Version Control

Track changes in your work directory:
```bash
git init ./work
git add -A
git commit -m "Initial chunking"
# Edit prompts...
git commit -m "Customized prompts"
```

## 🤝 Support

For issues or questions:
1. Check the status: `python pipeline_helper.py status`
2. Validate responses: `python pipeline_helper.py validate`
3. Review README files in each directory
4. Check individual file metadata (`*_meta.json` files)

---

*Built for flexibility and control in legal document conversion*