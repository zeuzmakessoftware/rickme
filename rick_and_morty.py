import os
import sys
import json
import asyncio
import uuid
import aiohttp
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydub import AudioSegment

# Load variables from .env if present
load_dotenv()

RICK_MODEL_TOKEN = "weight_0f762jdzgsy1dhpb86qxy4ssm"
MORTY_MODEL_TOKEN = "weight_w4c4frd1vbnzg6gtctt6newt5"

async def generate_speech_fakeyou(session, text, model_token, output_file, index):
    print(f"[{index}] Requesting TTS: {text[:40]}...")
    url = "https://api.fakeyou.com/tts/inference"
    payload = {
        "uuid_idempotency_token": str(uuid.uuid4()),
        "tts_model_token": model_token,
        "inference_text": text
    }
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    
    async with session.post(url, json=payload, headers=headers) as resp:
        data = await resp.json()
        if not data.get('success'):
            print(f"[{index}] Failed to start task: {data}")
            return False
            
        job_token = data['inference_job_token']
        
    # Poll for completion
    while True:
        poll_url = f"https://api.fakeyou.com/tts/job/{job_token}"
        async with session.get(poll_url, headers=headers) as poll_resp:
            poll_data = await poll_resp.json()
            
            status = poll_data.get('state', {}).get('status')
            if status == 'complete_success':
                audio_path = poll_data['state']['maybe_public_bucket_wav_audio_path']
                audio_url = f"https://cdn-2.fakeyou.com{audio_path}"
                
                print(f"[{index}] Downloading audio...")
                async with session.get(audio_url) as audio_resp:
                    content = await audio_resp.read()
                    with open(output_file, 'wb') as f:
                        f.write(content)
                print(f"[{index}] Saved {output_file}")
                return True
            elif status in ['failed', 'complete_failure', 'dead', 'attempt_failed']:
                print(f"[{index}] Job failed: {poll_data}")
                return False
                
        await asyncio.sleep(3)

def generate_conversation(topic):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("GEMINI_API_KEY environment variable is missing.")
        api_key = input("Please enter your Gemini API Key: ").strip()
        if not api_key:
            print("API Key is required.")
            sys.exit(1)
        os.environ["GEMINI_API_KEY"] = api_key
    
    client = genai.Client(api_key=api_key)
    prompt = f"""
Write a short, comedic conversation between Rick and Morty from 'Rick and Morty' where Rick teaches Morty about {topic}. 
The output MUST be formatted strictly as a JSON array of objects, where each object has a 'speaker' field (either 'Rick' or 'Morty') and a 'text' field containing their dialogue.
Make it very funny, in character, with Rick burping and being condescending, and Morty stuttering and being anxious. Provide ONLY the JSON array, no other text.
Keep it under 8 lines total so it generates somewhat quickly.
"""
    print("Generating conversation using Gemini...")
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        )
    )
    
    text = response.text.strip()
    if text.startswith("```json"):
        text = text[7:]
    if text.endswith("```"):
        text = text[:-3]
        
    return json.loads(text.strip())

async def main():
    if len(sys.argv) < 2:
        print("Usage: python rick_and_morty.py <topic>")
        print("Example: python rick_and_morty.py \"photosynthesis\"")
        sys.exit(1)
        
    topic = " ".join(sys.argv[1:])
    print(f"Topic: {topic}")
    
    try:
        convo = generate_conversation(topic)
    except Exception as e:
        print(f"Failed to generate conversation: {e}")
        return

    print("\n--- Generated conversation ---")
    for line in convo:
        print(f"{line['speaker']}: {line['text']}")
    print("----------------------------\n")
        
    print("Starting FakeYou TTS generation (this may take a few minutes)...")
    
    audio_files = []
    tasks = []
    
    async with aiohttp.ClientSession() as session:
        for i, line in enumerate(convo):
            speaker = line.get("speaker", "Rick")
            text = line.get("text", "")
            
            file_name = f"temp_{i}.wav"
            audio_files.append(file_name)
            
            token = RICK_MODEL_TOKEN if speaker.lower() == "rick" else MORTY_MODEL_TOKEN
            
            # Create async task for concurrent generation
            task = generate_speech_fakeyou(session, text, token, file_name, i)
            tasks.append(task)
            
        # Wait for all TTS generators to finish concurrently
        results = await asyncio.gather(*tasks)

    if not all(results):
        print("Warning: Some audio lines failed to generate.")

    print("\nCombining audio chunks with pydub...")
    combined = AudioSegment.empty()
    
    current_time_ms = 0
    filters = []
    
    import textwrap
    import subprocess
    
    for i, file in enumerate(audio_files):
        if os.path.exists(file):
            try:
                segment = AudioSegment.from_wav(file)
                segment_duration = len(segment)
                
                # Write subtitle text file for ffmpeg
                original_text = f"{convo[i].get('speaker', 'Unknown')}: {convo[i].get('text', '')}"
                
                # Wrap text to 50 characters max per line to fit the screen
                wrapped_text = "\n".join(textwrap.wrap(original_text, width=50))
                
                sub_file = f"temp_sub_{i}.txt"
                with open(sub_file, "w", encoding="utf-8") as f:
                    f.write(wrapped_text)
                
                start_sec = current_time_ms / 1000.0
                end_sec = (current_time_ms + segment_duration) / 1000.0
                
                filtercmd = f"drawtext=fontfile='/System/Library/Fonts/Supplemental/Arial.ttf':textfile='{sub_file}':enable='between(t,{start_sec:.2f},{end_sec:.2f})':fontcolor=white:fontsize=48:x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=black@0.5:boxborderw=5"
                filters.append(filtercmd)
                
                combined += segment
                current_time_ms += segment_duration
                
            except Exception as e:
                print(f"Error reading {file}: {e}")
            
    os.makedirs("outputs", exist_ok=True)
    output_filename = f"outputs/rick_and_morty_{topic}.mp3"
    combined.export(output_filename, format="mp3")
    print(f"Finished! Audio saved to {output_filename}")
    
    print("\nGenerating video with subtitles using ffmpeg...")
    import subprocess
    video_filename = f"outputs/rick_and_morty_{topic}.mp4"
    
    if filters and combined.duration_seconds > 0:
        total_duration_sec = combined.duration_seconds
        vf_string = ",".join(filters)
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=black:s=1280x720:d={total_duration_sec}",
            "-i", output_filename,
            "-vf", vf_string,
            "-c:a", "aac",
            "-b:a", "192k",
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            video_filename
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"Finished! Video saved to {video_filename}")
    else:
        print("No valid audio segments found, skipping video generation.")
    
    # Cleanup
    for i, file in enumerate(audio_files):
        if os.path.exists(file):
            os.remove(file)
        sub_file = f"temp_sub_{i}.txt"
        if os.path.exists(sub_file):
            os.remove(sub_file)

if __name__ == "__main__":
    asyncio.run(main())
