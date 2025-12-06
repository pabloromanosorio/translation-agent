import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

class Editor:
    def __init__(self, project_root: str):
        self.project_root = project_root
        self.memory_path = os.path.join(project_root, "project_memory")
        self.state_file = os.path.join(self.memory_path, "project_state.json")
        self.prompt_file = os.path.join(project_root, "prompts", "editor_prompt.txt")
        
        api_key = os.getenv("OPENROUTER_API_KEY")
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
            default_headers={"HTTP-Referer": "https://github.com/translation-agent"}
        )
        self.model_name = os.getenv("OPENROUTER_MODEL", "google/gemini-pro-1.5")

    def load_state(self):
        with open(self.state_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def run_critique(self):
        print("Editor Agent starting (Critique Phase)...")
        state = self.load_state()
        
        glossary_str = "\n".join([f"{t['term']} -> {t['translation']}" for t in state['glossary']])
        rules_str = "\n".join([f"{r['category']}: {r['rule']}" for r in state['style_rules']])
        
        with open(self.prompt_file, 'r') as f:
            template = f.read()

        for seg in state['segments']:
            if seg.get('status') != 'translated':
                continue 
            
            print(f"Critiquing segment {seg['id']}...")
            
            final_prompt = template.replace("{glossary}", glossary_str)\
                                   .replace("{rules}", rules_str)\
                                   .replace("{source_text}", seg['source_text'])\
                                   .replace("{draft_text}", seg['target_text'])

            try:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are a professional editor. Output JSON."},
                        {"role": "user", "content": final_prompt}
                    ],
                    response_format={"type": "json_object"}
                )
                result = json.loads(response.choices[0].message.content)
                
                seg['critique_notes'] = result.get('critique', '')
                seg['target_final'] = result.get('improved_translation', seg['target_text'])
                seg['status'] = 'reviewed'
                
            except Exception as e:
                print(f"Error critiquing segment {seg['id']}: {e}")

        with open(self.state_file, 'w', encoding='utf-8') as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
            
        self.update_worktable(state)
        print("Critique complete. Updated worktable.md")

    def update_worktable(self, state):
        with open(os.path.join(self.memory_path, "worktable.md"), 'w', encoding='utf-8') as f:
            f.write("# Translation Worktable (Reviewed)\n\n")
            f.write("| ID | Source | Draft | Final (Reviewed) | Critique |\n")
            f.write("| :--- | :--- | :--- | :--- | :--- |\n")
            for seg in state['segments']:
                src = seg['source_text'].replace('|', '\\|').replace('\n', '<br>')
                draft = seg['target_text'].replace('|', '\\|').replace('\n', '<br>')
                final = seg.get('target_final', '').replace('|', '\\|').replace('\n', '<br>')
                critique = str(seg.get('critique_notes', '')).replace('|', '\\|').replace('\n', '<br>')
                
                f.write(f"| {seg['id']} | {src} | {draft} | {final} | {critique} |\n")