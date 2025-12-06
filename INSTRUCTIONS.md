# Translation Agent Setup & Usage Instructions

## Model Configuration
- Currently configured to use: **Claude Opus 4.5** via OpenRouter
- API Key: Stored in `.env` file
- Model name: `anthropic/claude-opus-4.5`

## Fix for Translation JSON Formatting Issues

### Problem
The translation phase fails with "Expecting value: line 1 column 1 (char 0)" error, which occurs when Claude Opus 4.5 doesn't return properly formatted JSON.

### Solution
The issue can be fixed by ensuring the prompt specifically asks for valid JSON format. To fix this, you need to modify the system message in the translator.py file to be more explicit about JSON format requirements.

### Steps to Fix
1. Edit the translator.py file to make the JSON format request more explicit
2. For the translator, modify the system message to be more specific:
   - From: "You are a professional translator. Output JSON."
   - To: "You are a professional translator. Output only valid JSON with no additional text, comments, or markdown formatting."

## Chat Session Context Management

### Context Preservation
- Yes, the `chat` command maintains context of the entire document throughout the session
- The system loads the complete project state including:
  - Source text segments
  - Glossary terms
  - Style rules
  - Previous translations
  - Critiques and feedback

### How It Works
1. When you run `python3 main.py chat`, the session:
   - Loads the complete project_state.json
   - Preserves all document segments and their relationships
   - Maintains translation memory and glossary
   - Keeps track of previous interactions and corrections

### Best Practices for Chat Sessions
1. Start with `harvest` to load your document
2. Run `analyze` to create initial glossary and rules
3. Use `chat` for interactive translation work
4. During chat, you can refer to any part of the document
5. The system remembers all changes and updates the project state

## Complete Workflow
1. **Prepare**: Place source files in `/input/source/`
2. **Harvest**: Run `python3 main.py harvest`
3. **Analyze**: Run `python3 main.py analyze` (uses Claude Opus 4.5)
4. **Translate**: Run `python3 main.py translate` OR `python3 main.py chat`
5. **Critique**: Run `python3 main.py critique` (uses Claude Opus 4.5)

## API Usage
- All AI processing uses Claude Opus 4.5 as configured
- API calls are managed automatically by the system
- Each phase makes appropriate API requests based on your files

## Troubleshooting
- If translation fails with JSON error, use `chat` mode instead (it handles context better)
- Make sure your .env file has a valid OpenRouter API key
- Check that source files are in the correct input directories
- Verify the project_state.json file exists after harvest
- If JSON formatting errors persist, consider using the interactive chat mode

## File Locations
- Source files: `/input/source/`
- Reference files: `/input/references/`
- Translation memory: `/input/tm/`
- Project state: `/project_memory/project_state.json`
- Outputs: `/output/final/`
- Prompts: `/prompts/`
- Working files: `/project_memory/`

## Important Notes
- Claude Opus 4.5 is excellent for context-aware translation
- The chat mode preserves the entire document context across conversations
- For best results with longer documents, use the chat command
- The system maintains translation consistency across all segments