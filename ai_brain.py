import os
import datetime
import webbrowser
import subprocess
import urllib.parse
import re
import requests
import psutil
import ctypes

try:
    import google.generativeai as genai
except ImportError:
    try:
        from google import genai
    except ImportError:
        genai = None

import config

class AIBrain:
    def __init__(self):
        self.gemini_model = None
        self._init_gemini()

    def _init_gemini(self):
        key = getattr(config, "GEMINI_API_KEY", "").strip()
        if key and genai:
            try:
                if hasattr(genai, "configure"):
                    genai.configure(api_key=key)
                    self.gemini_model = genai.GenerativeModel("gemini-1.5-flash")
                    print("[AIBrain] Google Gemini API initialized successfully.")
            except Exception as e:
                print(f"[AIBrain] Gemini init note: {e}")
        else:
            self.gemini_model = None

    def reload_api_key(self):
        """Reload Gemini API model when user updates key in UI Settings."""
        self._init_gemini()
        return self.gemini_model is not None

    def _adjust_volume(self, action: str):
        """Hardware media key simulation via Win32 API."""
        VK_VOLUME_MUTE = 0xAD
        VK_VOLUME_DOWN = 0xAE
        VK_VOLUME_UP = 0xAF
        try:
            user32 = ctypes.windll.user32
            if action == "up":
                for _ in range(5):
                    user32.keybd_event(VK_VOLUME_UP, 0, 0, 0)
                    user32.keybd_event(VK_VOLUME_UP, 0, 2, 0)
            elif action == "down":
                for _ in range(5):
                    user32.keybd_event(VK_VOLUME_DOWN, 0, 0, 0)
                    user32.keybd_event(VK_VOLUME_DOWN, 0, 2, 0)
            elif action == "mute":
                user32.keybd_event(VK_VOLUME_MUTE, 0, 0, 0)
                user32.keybd_event(VK_VOLUME_MUTE, 0, 2, 0)
        except Exception as e:
            print(f"[AIBrain] Volume control error: {e}")

    def _get_chrome_browser(self):
        """Locate and register Windows Google Chrome executable, fallback to system default."""
        chrome_paths = [
            "C:/Program Files/Google/Chrome/Application/chrome.exe",
            "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
            os.path.expanduser("~") + "/AppData/Local/Google/Chrome/Application/chrome.exe"
        ]
        for path in chrome_paths:
            if os.path.exists(path):
                try:
                    webbrowser.register('chrome', None, webbrowser.BackgroundBrowser(path))
                    return webbrowser.get('chrome')
                except Exception:
                    pass
        return webbrowser.get()

    def _open_in_browser(self, query: str) -> str:
        """
        Detect direct domain URLs (e.g. 'aaravsharma.netlify.app', 'github.com') vs search queries.
        Opens directly in Google Chrome without stray quotes or search wrapper.
        """
        clean_query = re.sub(
            r'^(search google for|search for|search about|search|google search|look up|find out about|tell me about|visit|go to|open website|open)\s+',
            '', query, flags=re.IGNORECASE
        ).strip()

        if not clean_query:
            clean_query = query.strip()

        # Domain TLD pattern (e.g. aaravsharma.netlify.app, github.com, etc.)
        domain_pattern = r'^(https?://)?([\w-]+\.)+[\w-]+(/.*)?$'

        if re.match(domain_pattern, clean_query, re.IGNORECASE) and not ' ' in clean_query:
            target_url = clean_query if clean_query.startswith(('http://', 'https://')) else f"https://{clean_query}"
        else:
            encoded_query = urllib.parse.quote(clean_query)
            target_url = f"https://www.google.com/search?q={encoded_query}"

        print(f"[AIBrain] Navigating to Chrome URL: {target_url}")

        try:
            browser = self._get_chrome_browser()
            browser.open_new_tab(target_url)
        except Exception as e:
            print(f"[AIBrain] Error opening Chrome: {e}, using fallback")
            webbrowser.open_new_tab(target_url)

        return clean_query

    def _launch_laptop_app(self, app_query: str) -> str:
        """
        Scan Windows Start Menu shortcuts and program directories to launch ANY app on laptop.
        e.g. 'beatwave pc', 'chrome', 'spotify', 'photoshop', 'excel', 'word', 'obs', etc.
        """
        clean_target = re.sub(r'^(run|open|launch|start)\s+', '', app_query.lower()).strip()
        clean_target_no_pc = clean_target.replace(' pc', '').replace(' app', '').strip()

        if not clean_target_no_pc:
            return "Please specify the application name to launch, boss."

        search_paths = [
            r'C:\ProgramData\Microsoft\Windows\Start Menu\Programs',
            os.path.expanduser(r'~\AppData\Roaming\Microsoft\Windows\Start Menu\Programs'),
            r'C:\Users\Public\Desktop',
            os.path.expanduser(r'~\Desktop')
        ]

        found_path = None
        found_name = None

        # Search Start Menu Shortcuts (.lnk / .exe)
        for sp in search_paths:
            if not os.path.exists(sp):
                continue
            for root, dirs, files in os.walk(sp):
                for f in files:
                    if f.endswith('.lnk') or f.endswith('.exe') or f.endswith('.url'):
                        fname_clean = f.lower().replace('.lnk', '').replace('.exe', '').replace('.url', '')
                        if clean_target_no_pc in fname_clean or fname_clean in clean_target_no_pc:
                            found_path = os.path.join(root, f)
                            found_name = f.replace('.lnk', '').replace('.exe', '').replace('.url', '')
                            break
                if found_path:
                    break
            if found_path:
                break

        if found_path:
            try:
                os.startfile(found_path)
                return f"Launching '{found_name}' on your laptop, boss."
            except Exception as e:
                print(f"[AIBrain] os.startfile error: {e}")

        # Fallback to Windows shell start
        try:
            subprocess.Popen(["cmd.exe", "/c", f'start "" "{clean_target_no_pc}"'], shell=True)
            return f"Executing laptop program '{clean_target_no_pc}', boss."
        except Exception as e:
            return f"Could not launch '{clean_target_no_pc}': {e}"

    def _answer_via_wikipedia(self, query: str) -> str:
        """Query Wikipedia REST API for concise summaries."""
        headers = {'User-Agent': 'JarvisAI/3.0 (Stark Mark LXXXV Neural Core)'}
        clean_q = re.sub(r'^(what is|who is|tell me about|where is|define|explain|search about|search for)\s+', '', query, flags=re.IGNORECASE).strip()
        if not clean_q:
            return ""

        try:
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(clean_q)}"
            r = requests.get(url, headers=headers, timeout=3.5)
            if r.status_code == 200:
                data = r.json()
                extract = data.get('extract', '')
                if extract:
                    sentences = extract.split('. ')
                    summary = '. '.join(sentences[:2])
                    if not summary.endswith('.'):
                        summary += '.'
                    return summary
        except Exception as e:
            print(f"[AIBrain] Wiki search error: {e}")
        return ""

    def _answer_via_duckduckgo(self, query: str) -> str:
        """Query DuckDuckGo for real-time web answers."""
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        try:
            r = requests.post("https://html.duckduckgo.com/html/", data={'q': query}, headers=headers, timeout=4.0)
            if r.status_code == 200:
                snippets = re.findall(r'result__snippet[^>]*>(.*?)</a>', r.text, re.DOTALL)
                clean_snippets = [re.sub(r'<[^>]+>', '', s).strip() for s in snippets if s.strip()]
                if clean_snippets:
                    snippet = clean_snippets[0]
                    snippet = snippet.replace("&#x27;", "'").replace("&quot;", '"').replace("&amp;", "&")
                    sentences = snippet.split('. ')
                    summary = '. '.join(sentences[:2])
                    if not summary.endswith('.'):
                        summary += '.'
                    return summary
        except Exception as e:
            print(f"[AIBrain] DDG search error: {e}")
        return ""

    def _calculate_math(self, query: str) -> str:
        """Evaluate simple math expressions safely."""
        clean_expr = re.sub(r'^(calculate|what is|compute|solve|how much is)\s+', '', query, flags=re.IGNORECASE).strip()
        clean_expr = clean_expr.replace('x', '*').replace('plus', '+').replace('minus', '-').replace('times', '*').replace('divided by', '/').replace('by', '/')
        match = re.search(r'[\d\.\s\+\-\*\/\(\)]+', clean_expr)
        if match:
            expr_str = match.group(0).strip()
            if expr_str and any(c.isdigit() for c in expr_str):
                try:
                    # Safe arithmetic evaluation
                    allowed_chars = set("0123456789+-*/. ()")
                    if all(c in allowed_chars for c in expr_str):
                        val = eval(expr_str, {"__builtins__": None}, {})
                        return f"{expr_str} equals {val}, boss."
                except Exception:
                    pass
        return ""

    def process_command(self, query: str) -> tuple[str, bool]:
        """
        Process incoming voice/text query with strict intent classification.
        Returns tuple: (Response_Text, Should_Put_Jarvis_To_Sleep)
        """
        query_lower = query.lower().strip()
        if not query_lower:
            return "", False

        # --- 1. CREATOR & IDENTITY (AARAV SHARMA) ---
        if any(w in query_lower for w in ["who created you", "who made you", "who is your creator", "who built you", "who designed you"]):
            return (
                "I was created by the brilliant visionary engineer and developer, Aarav Sharma. "
                "Aarav Sharma engineered my neural core, designed my Mark LXXXV holographic HUD interface, "
                "and endowed me with autonomous AI capabilities to serve as your ultimate personal assistant, boss."
            ), False

        if any(w in query_lower for w in ["who are you", "what is your name"]):
            return "I am N.O.V.A. — Neural Operations & Vision Assistant. Engineered by Aarav Sharma as your autonomous desktop AI assistant.", False

        if any(w in query_lower for w in ["hello", "hi nova", "hey nova", "hi jarvis", "hey jarvis", "good morning", "good evening"]):
            return "Greetings, boss! NOVA systems are online and fully operational. How can I assist you?", False

        # --- 2. GO TO SLEEP / STANDBY ---
        if any(cmd in query_lower for cmd in ["exit", "stop", "sleep", "go to sleep", "bye", "goodbye", "standby", "quit"]):
            return "Entering background standby mode. Clap twice whenever you need me, boss.", True

        # --- 3. SYSTEM VOLUME CONTROLS ---
        if "volume up" in query_lower or "increase volume" in query_lower:
            self._adjust_volume("up")
            return "Increasing master volume.", False

        if "volume down" in query_lower or "decrease volume" in query_lower:
            self._adjust_volume("down")
            return "Decreasing master volume.", False

        if "mute" in query_lower:
            self._adjust_volume("mute")
            return "Toggling audio mute.", False

        # --- 4. TIME, DATE & SYSTEM DIAGNOSTICS ---
        if "time" in query_lower or "what time" in query_lower:
            now_str = datetime.datetime.now().strftime("%I:%M %p")
            return f"The current system time is {now_str}, boss.", False

        if "date" in query_lower or "today's date" in query_lower:
            today_str = datetime.datetime.now().strftime("%A, %B %d, %Y")
            return f"Today is {today_str}, boss.", False

        if any(w in query_lower for w in ["system status", "cpu", "ram", "memory"]):
            cpu_val = psutil.cpu_percent(interval=0.1)
            ram_val = psutil.virtual_memory().percent
            return f"System telemetry nominal. CPU usage is at {cpu_val:.1f} percent, and RAM memory is at {ram_val:.1f} percent capacity.", False

        # --- 5. MATHEMATICAL CALCULATIONS ---
        if any(kw in query_lower for kw in ["calculate", "compute", "solve", "+", "-", "*", "/"]) or ("what is" in query_lower and any(c.isdigit() for c in query_lower)):
            math_res = self._calculate_math(query)
            if math_res:
                return math_res, False

        # --- 6. LAPTOP APPLICATION LAUNCHER (e.g. "run beatwave pc", "open spotify", etc.) ---
        if query_lower.startswith("run ") or query_lower.startswith("open ") or query_lower.startswith("launch ") or query_lower.startswith("start "):
            if any(w in query_lower for w in ["chrome", "google chrome"]):
                self._open_in_browser("google.com")
                return "Launching Google Chrome browser, boss.", False

            if any(w in query_lower for w in ["edge", "microsoft edge"]):
                try:
                    subprocess.Popen(["cmd.exe", "/c", "start msedge"], shell=True)
                    return "Launching Microsoft Edge browser, boss.", False
                except Exception:
                    self._open_in_browser("google.com")
                    return "Opening web browser, boss.", False

            if "youtube" in query_lower:
                webbrowser.open("https://www.youtube.com")
                return "Opening YouTube, boss.", False

            if "notepad" in query_lower:
                subprocess.Popen(["notepad.exe"])
                return "Launching Notepad.", False

            if "calculator" in query_lower or "calc" in query_lower:
                subprocess.Popen(["calc.exe"])
                return "Opening Calculator.", False

            if "cmd" in query_lower or "terminal" in query_lower:
                subprocess.Popen(["cmd.exe"])
                return "Opening Command Prompt terminal.", False

            if "task manager" in query_lower:
                subprocess.Popen(["taskmgr.exe"])
                return "Opening Task Manager.", False

            app_resp = self._launch_laptop_app(query_lower)
            return app_resp, False

        # --- 7. EXPLICIT WEB BROWSER SEARCH INTENT ---
        explicit_search_keywords = ["search", "google", "look up", "browse", "open website", "find on web", "visit", "open chrome", "go to http", "go to https"]
        is_explicit_search = any(kw in query_lower for kw in explicit_search_keywords)

        if is_explicit_search:
            term = self._open_in_browser(query)
            ans = self._answer_via_wikipedia(term) or self._answer_via_duckduckgo(term)
            if ans:
                return f"Opening Google Chrome for '{term}'. {ans}", False
            return f"Opening Google Chrome and searching for '{term}', boss.", False

        # --- 8. CONVERSATIONAL / GENERAL QUESTION ANSWERING INTENT (NO BROWSER LAUNCH!) ---
        # Tier A: Gemini Generative AI (if user configured custom key)
        if self.gemini_model:
            try:
                prompt = (
                    "You are NOVA, an advanced AI assistant created by Stark Industries for Aarav Sharma. "
                    "Respond concisely, politely, and intelligently (under 3 sentences) to the user's query: "
                    f"\"{query}\""
                )
                response = self.gemini_model.generate_content(prompt)
                if response and response.text:
                    return response.text.strip(), False
            except Exception as e:
                print(f"[AIBrain] Gemini API error: {e}")

        # Tier B: Local Wikipedia Summary (Spoken directly without opening browser)
        wiki_ans = self._answer_via_wikipedia(query)
        if wiki_ans:
            return wiki_ans, False

        # Tier C: Local DuckDuckGo Answer Snippet (Spoken directly without opening browser)
        ddg_ans = self._answer_via_duckduckgo(query)
        if ddg_ans:
            return ddg_ans, False

        # Tier D: Conversational Fallback (Direct voice response, NO browser launch!)
        return f"I understand your query regarding '{query}'. Systems are ready for your next command, boss.", False


