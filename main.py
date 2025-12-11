import gradio as gr
import pyttsx3
import PyPDF2
import os
import tempfile
import threading

# Global variable to control reading
stop_signal = False

def convert_pdf_to_audio(pdf_file,voice_type,reading_speed):
    global stop_signal
    stop_signal=False
    
    try:
        #DEBUG : check what type of object we received 
        print(f"DEBUG : pdf_file type: {type(pdf_file)}")
        
        # Handle the file object from Gradio
        # Gradio 4.x send atuple: (temp_file_path, original_filename)
        if isinstance (pdf_file,tuple):
            pdf_path= pdf_file[0] # Get the temp file path
        elif isinstance (pdf_file,str):
            #It's a fle path string
            pdf_path = pdf_file
        elif hasattr(pdf_file,'name'):
             # It's a file object with .name attribute
            pdf_path = pdf_file.name
        else:
            # Last resort: save whatever we got to a temp file
            file_bytes = pdf_file if isinstance(pdf_file, bytes) else str(pdf_file).encode()
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp:
                tmp.write(file_bytes)
                pdf_path = tmp.name
        
        print(f"DEBUG: Using file path: {pdf_path}")
        
        # Read PDF
        with open(pdf_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            
            # Initialize TTS engine
            engine = pyttsx3.init()
            
            # Configure voice based on selection
            voices = engine.getProperty('voices')
            if voice_type == "Male" and len(voices) > 0:
                engine.setProperty('voice', voices[0].id)
            elif voice_type == "Female" and len(voices) > 1:
                engine.setProperty('voice', voices[1].id)
            
            # Set reading speed (100-200 range)
            speed = 150
            if reading_speed == "Slow":
                speed = 100
            elif reading_speed == "Fast":
                speed = 200
            engine.setProperty('rate', speed)
            
            engine.setProperty('volume', 1.0)
            
            # Extract all text
            all_text = ""
            total_pages = len(pdf_reader.pages)
            
            for i, page in enumerate(pdf_reader.pages):
                if stop_signal:
                    return "⏹️ Reading stopped by user", None
                    
                text = page.extract_text()
                if text and text.strip():
                    # Clean text
                    clean_text = ' '.join(text.split())
                    all_text += clean_text + " "
            
            if not all_text.strip():
                return "⚠️ No readable text found in PDF", None
            
            # Create output audio file
            output_path = pdf_path.replace('.pdf', '.mp3')
            engine.save_to_file(all_text, output_path)
            engine.runAndWait()
            
            # Clean up temp PDF file if we created it
            if pdf_path != pdf_file and not isinstance(pdf_file, str):
                try:
                    os.unlink(pdf_path)
                except:
                    pass
            
            return f"✅ Successfully converted {total_pages} pages to audio!", output_path
            
    except Exception as e:
        print(f"DEBUG ERROR DETAILS: {str(e)}")
        return f"❌ Error: {str(e)}", None

def stop_reading():
    global stop_signal
    stop_signal = True
    return "🛑 Stop signal sent..."

# Create the web interface
with gr.Blocks(title="PDF to Audio Converter", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 📚 PDF to Audio Converter")
    gr.Markdown("Upload a PDF file and convert it to spoken audio")
    
    with gr.Row():
        with gr.Column():
            # Input section
            pdf_input = gr.File(label="Upload PDF", file_types=[".pdf"])
            
            with gr.Row():
                voice_select = gr.Dropdown(
                    choices=["Male", "Female", "Default"],
                    value="Default",
                    label="Voice Type"
                )
                
                speed_select = gr.Dropdown(
                    choices=["Slow", "Normal", "Fast"],
                    value="Normal",
                    label="Reading Speed"
                )
            
            with gr.Row():
                convert_btn = gr.Button("🚀 Convert to Audio", variant="primary")
                stop_btn = gr.Button("⏹️ Stop Reading", variant="secondary")
        
        with gr.Column():
            # Output section
            status_output = gr.Textbox(label="Status", interactive=False)
            audio_output = gr.Audio(label="Download Audio", type="filepath")
    
    # Examples
    gr.Markdown("### Try with sample PDFs:")
    gr.Examples(
        examples=[],
        inputs=pdf_input,
        outputs=[status_output, audio_output],
        fn=convert_pdf_to_audio,
        cache_examples=False
    )
    
    # Instructions
    with gr.Accordion("📖 Instructions", open=False):
        gr.Markdown("""
        1. **Upload** a PDF file using the upload button
        2. **Select** voice type and reading speed (optional)
        3. Click **"Convert to Audio"** to start conversion
        4. **Download** the generated audio file
        5. Use **"Stop Reading"** to cancel if needed
        
        **Note:** The conversion might take a few moments depending on PDF size.
        """)
    
    # Connect buttons to functions
    convert_btn.click(
        fn=convert_pdf_to_audio,
        inputs=[pdf_input, voice_select, speed_select],
        outputs=[status_output, audio_output]
    )
    
    stop_btn.click(
        fn=stop_reading,
        inputs=[],
        outputs=[status_output]
    )

# Launch the app
if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        share=False
    )