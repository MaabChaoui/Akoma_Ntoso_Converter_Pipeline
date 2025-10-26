API RESPONSES OUTPUT
==================================================

Generated: 2025-10-25 16:40:22
Source prompts: ./work/prompts/civil_law
Total responses: 92/111
Partial success (XML invalid): 19
Success rate: 82.9%
Mode: LIVE API

Directories:
- raw_responses/: Raw API responses for each attempt
- errors/: Detailed error logs for failed attempts

Files:
- response_XXX.xml: Final (cleaned) response for each prompt
- response_XXX_meta.json: Metadata including validation status
- error_XXX.json: Error details for failed prompts
- api_summary.json: Overall summary with statistics

⚠️  Some responses have XML validation errors but were saved anyway.
   Review these responses manually before merging.

You can now review and edit responses if needed.

Next step: Merge XML
Command: python akn_pipeline.py merge work/responses/civil_law_2
