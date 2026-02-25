# Rick and Morty Conversation Text-to-Video Generator

A Python script that generates a comedic, in-character conversation between Rick and Morty about any given topic. It uses Google's Gemini (or any OpenRouter model) to write the script, generates audio for each character using the FakeYou TTS API, and then stitches the audio together with subtitles into a final video (`.mp4`) and audio file (`.mp3`) using `ffmpeg` and `pydub`. 

## Features
- **AI Conversation Generation**: Automatically writes a funny ≈15-line script using Gemini (`gemini-2.5-flash` by default) or any conversational model on OpenRouter.
- **Voice Synthesis**: Generates accurate character voices for Rick and Morty using FakeYou.
- **Video & Audio Export**: Combines the generated audio clips with on-screen subtitles and exports an `.mp3` audio file and `.mp4` video.
- **Auto-Play**: Automatically opens the `.mp4` video file once the rendering is complete.

## Prerequisites
- Python 3.8+
- [FFmpeg](https://ffmpeg.org/download.html) installed and available in your system's PATH.

### Python Dependencies
Install the required Python packages (or use the provided virtual environment):
```bash
pip install aiohttp python-dotenv google-genai pydub
```

## Environment Variables
The script relies on access tokens and API keys. You can place them in a `.env` file in the same directory, or they will be prompted at runtime if missing.

- `GEMINI_API_KEY`: Required if using the default `gemini-2.5-flash` model.
- `OPENROUTER_API_KEY`: Required if using a third-party model through OpenRouter (indicated by a `/` in the model name, e.g., `openai/gpt-4o`).

*(Note: The FakeYou TTS API tokens for Rick and Morty are hardcoded into the script).*

## How to Use

Run the script from your terminal, passing the topic you want Rick and Morty to discuss:

```bash
python rick_and_morty.py <topic>
```

**Example (Default Gemini model):**
```bash
python rick_and_morty.py "photosynthesis"
```

**Example (Custom OpenRouter model):**
```bash
python rick_and_morty.py --model openai/gpt-4o "black holes"
```

### Output
The script will output progress in the terminal and save the final generated files into an `outputs/` folder in the current directory:
- `outputs/rick_and_morty_<topic>.mp3`
- `outputs/rick_and_morty_<topic>.mp4`

Once generation is finished, the script will attempt to automatically open and play the video.
