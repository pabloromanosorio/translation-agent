import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class Analyst:
    def __init__(self, project_root: str):
        self.project_root = project_root
        self.memory_path = os.path.join(project_root, "project_memory")
        self.state_file = os.path.join(self.memory_path, "project_state.json")
        self.prompt_file = os.path.join(project_root, "prompts", "analyst_prompt.txt")
        
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            print("WARNING: OPENROUTER_API_KEY not found.")
        
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={
                "HTTP-Referer": "https://github.com/translation-agent", # Placeholder
                "X-Title": "Translation Agent"
            }
        )
        self.model_name = os.getenv("OPENROUTER_MODEL", "google/gemini-pro-1.5")

    def load_state(self):
        with open(self.state_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def generate_constitution(self):
        print(f"Analyst Agent starting... using model {self.model_name}")
        state = self.load_state()
        
        full_text = "\n".join([s['source_text'] for s in state['segments']])
        refs_text = ""
        if 'references' in state:
            for ref in state['references']:
                refs_text += f"--- File: {ref['filename']} ---\n{ref['content_snippet']}\n"

        with open(self.prompt_file, 'r', encoding='utf-8') as f:
            prompt_template = f.read()

        final_prompt = prompt_template.replace("{source_text}", full_text).replace("{reference_text}", refs_text)

        try:
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant designed to output JSON."},
                    {"role": "user", "content": final_prompt}
                ],
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            analysis_json = json.loads(content)
            
            state['glossary'] = analysis_json.get('glossary', [])
            state['style_rules'] = analysis_json.get('style_rules', [])
            
            with open(self.state_file, 'w', encoding='utf-8') as f:
                json.dump(state, f, indent=2, ensure_ascii=False)
                
            self.create_markdown_views(state)
            print("Analysis complete. Check project_memory/glossary.md and rules.md")
            
        except Exception as e:
            print(f"Error calling OpenRouter: {e}")

    def create_markdown_views(self, state):
        with open(os.path.join(self.memory_path, "glossary.md"), 'w', encoding='utf-8') as f:
            f.write("# Project Glossary\n\n")
            f.write("| Term (English) | Translation (Spanish) | Notes |\n")
            f.write("| :--- | :--- | :--- |\n")
            for item in state['glossary']:
                f.write(f"| {item['term']} | {item['translation']} | {item['notes']} |\n")

        with open(os.path.join(self.memory_path, "style_rules.md"), 'w', encoding='utf-8') as f:
            f.write("# Style Rules\n\n")
            f.write("| Category | Rule | Strictness |\n")
            f.write("| :--- | :--- | :--- |\n")
            for item in state['style_rules']:
                f.write(f"| {item['category']} | {item['rule']} | {item['strictness']} |\n")