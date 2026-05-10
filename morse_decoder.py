import time
import threading
import string
from pynput import keyboard
import ollama

from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from rich.text import Text

# Standard International Morse Code
MORSE_DICT = {
    '.-': 'A', '-...': 'B', '-.-.': 'C', '-..': 'D', '.': 'E',
    '..-.': 'F', '--.': 'G', '....': 'H', '..': 'I', '.---': 'J',
    '-.-': 'K', '.-..': 'L', '--': 'M', '-.': 'N', '---': 'O',
    '.--.': 'P', '--.-': 'Q', '.-.': 'R', '...': 'S', '-': 'T',
    '..-': 'U', '...-': 'V', '.--': 'W', '-..-': 'X', '-.--': 'Y',
    '--..': 'Z', '.----': '1', '..---': '2', '...--': '3',
    '....-': '4', '.....': '5', '-....': '6', '--...': '7',
    '---..': '8', '----.': '9', '-----': '0'
}
REVERSE_MORSE_DICT = {v: k for k, v in MORSE_DICT.items()}

class MorseDecoderApp:
    def __init__(self):
        self.running = True
        self.state = "CALIBRATING"  # CALIBRATING, LISTENING, THINKING, RESPONDING
        
        # Timing / Auto-baud State
        self.taps = []
        self.base_unit = 0.2  # Will be overridden by auto-baud
        
        # Input State
        self.is_pressed = False
        self.press_time = 0.0
        self.last_release_time = time.time()
        
        # Buffers
        self.current_morse = ""
        self.completed_text = ""
        
        # LLM Output
        self.llm_response_text = ""
        self.llm_response_morse = ""

    def encode_morse(self, text):
        """Encodes LLM response back into Morse string."""
        clean_text = text.upper()
        encoded = []
        for char in clean_text:
            if char in REVERSE_MORSE_DICT:
                encoded.append(REVERSE_MORSE_DICT[char])
            elif char in string.whitespace:
                encoded.append("/")
        return " ".join(encoded)

    def on_press(self, key):
        if key == keyboard.Key.esc:
            self.running = False
            return False
            
        if key == keyboard.Key.space:
            if self.state == "RESPONDING":
                # Reset for next message on first tap
                self.completed_text = ""
                self.llm_response_text = ""
                self.llm_response_morse = ""
                self.state = "LISTENING"
                
            if not self.is_pressed:
                self.is_pressed = True
                self.press_time = time.time()

    def on_release(self, key):
        if key == keyboard.Key.space and self.is_pressed:
            self.is_pressed = False
            duration = time.time() - self.press_time
            self.last_release_time = time.time()
            
            if self.state == "CALIBRATING":
                self.taps.append(duration)
                if len(self.taps) == 5:
                    # Auto-baud: average of first 5 taps sets the 'dot' duration
                    self.base_unit = sum(self.taps) / len(self.taps)
                    self.state = "LISTENING"
            
            elif self.state == "LISTENING":
                # Classify pulse width (threshold is 2x dot length)
                if duration < self.base_unit * 2:
                    self.current_morse += "."
                else:
                    self.current_morse += "-"

    def process_framing(self):
        """Continuously checks framing gaps to assemble characters/words/submissions."""
        while self.running:
            time.sleep(0.05)
            if self.state != "LISTENING" or self.is_pressed:
                continue
                
            idle_time = time.time() - self.last_release_time
            
            # Letter Gap (3 units)
            if idle_time > self.base_unit * 2.5 and self.current_morse:
                char = MORSE_DICT.get(self.current_morse, "?")
                self.completed_text += char
                self.current_morse = ""
                
            # Word Gap (7 units)
            if idle_time > self.base_unit * 6 and self.completed_text:
                if not self.completed_text.endswith(" "):
                    self.completed_text += " "
                    
            # Submit to LLM (15 units or minimum 2.5 seconds idle)
            submit_threshold = max(2.5, self.base_unit * 15)
            if idle_time > submit_threshold and self.completed_text.strip():
                self.trigger_llm()

    def trigger_llm(self):
        """Spawns thread to prevent UI freezing while LLM thinks."""
        self.state = "THINKING"
        prompt = self.completed_text.strip()
        threading.Thread(target=self._fetch_llm, args=(prompt,), daemon=True).start()

    def _fetch_llm(self, prompt):
        try:
            res = ollama.chat(model='llama3', messages=[{'role': 'user', 'content': prompt}])
            reply = res['message']['content']
            self.llm_response_text = reply
            self.llm_response_morse = self.encode_morse(reply)
        except Exception as e:
            self.llm_response_text = f"[red]Error contacting Ollama:[/red] {e}"
            self.llm_response_morse = "-.-. .-. .- ... ...."
        finally:
            self.state = "RESPONDING"

    def build_layout(self):
        """Constructs the rich UI dashboard dynamically."""
        layout = Layout()
        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main")
        )
        layout["main"].split_row(
            Layout(name="input_panel", ratio=1),
            Layout(name="output_panel", ratio=2)
        )

        # Header
        header_text = Text("📡 MorseDecoder AI Protocol - Press [SPACE] to tap, [ESC] to quit", style="bold white on deep_sky_blue1", justify="center")
        layout["header"].update(Panel(header_text))

        # Input Panel
        if self.state == "CALIBRATING":
            status = f"[bold yellow]AUTO-BAUD CALIBRATION[/bold yellow]\n\nTap spacebar quickly 5 times (5 dots).\nTaps logged: {len(self.taps)}/5"
        else:
            status = f"[green]● Live Listener Active[/green] (Dot Speed: {self.base_unit:.3f}s)\n\n"
            status += f"Pulse Buffer:  [bold yellow]{self.current_morse}[/bold yellow]_\n"
            status += f"Decoded TX:    [bold white]{self.completed_text}[/bold white]"
            if self.state == "LISTENING" and not self.is_pressed and not self.current_morse:
                idle = time.time() - self.last_release_time
                status += f"\n\n[dim]Idle: {idle:.1f}s (Sending at 2.5s)[/dim]"
                
        layout["input_panel"].update(Panel(status, title="Uplink (User TX)", border_style="cyan"))

        # Output Panel
        if self.state in ["CALIBRATING", "LISTENING"]:
            out_status = "[dim]Awaiting complete transmission...[/dim]"
        elif self.state == "THINKING":
            out_status = "[bold cyan]Transmitting to LLM...[/bold cyan] ⏳"
        elif self.state == "RESPONDING":
            out_status = f"[bold green]LLM Text Reply:[/bold green]\n{self.llm_response_text}\n\n"
            out_status += f"[bold yellow]Morse Encoded Reply:[/bold yellow]\n{self.llm_response_morse}\n\n"
            out_status += "[dim](Tap spacebar to start a new transmission)[/dim]"
            
        layout["output_panel"].update(Panel(out_status, title="Downlink (LLM RX)", border_style="green"))
        
        return layout

    def run(self):
        # Start framing thread
        threading.Thread(target=self.process_framing, daemon=True).start()
        
        # Start keyboard listener hook
        listener = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        listener.start()

        # Run UI Render Loop
        with Live(self.build_layout(), refresh_per_second=15, screen=True) as live:
            while self.running:
                live.update(self.build_layout())
                time.sleep(0.05)

if __name__ == "__main__":
    app = MorseDecoderApp()
    app.run()