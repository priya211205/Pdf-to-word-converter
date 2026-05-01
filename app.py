from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Response
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import shutil
from converter import LayoutAwareConverter

app = FastAPI(title="PDF to Word Converter API")

# Enable CORS for frontend interaction
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
OUTPUT_DIR = "outputs"

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

@app.post("/convert")
async def convert_pdf_to_word(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    high_accuracy: bool = False
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    job_id = str(uuid.uuid4())
    # Sanitize filename
    safe_filename = "".join(c for c in file.filename if c.isalnum() or c in "._- ").strip()
    input_path = os.path.join(UPLOAD_DIR, f"{job_id}_{safe_filename}")
    output_filename = f"{os.path.splitext(safe_filename)[0]}.docx"
    output_path = os.path.join(OUTPUT_DIR, f"{job_id}_{output_filename}")

    # Save uploaded file
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        converter = LayoutAwareConverter(
            input_path, 
            output_path, 
            high_accuracy=high_accuracy, 
            debug=False
        )
        converter.convert()
        
        # We return the file immediately in this simple version, 
        # but in a real app you might want to provide a download link.
        # Read file into memory and return response
        with open(output_path, "rb") as f:
            content = f.read()
        
        return Response(
            content=content,
            media_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            headers={"Content-Disposition": f'attachment; filename="{output_filename}"'}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Schedule cleanup of temp files
        background_tasks.add_task(cleanup_files, input_path, output_path)

def cleanup_files(input_path, output_path):
    # In a production app, you might want to keep them for a bit
    # but for now we'll delete them after the response is sent.
    try:
        # Wait a bit to ensure the file was sent (FileResponse is async)
        # However, BackgroundTasks run after the response is sent.
        if os.path.exists(input_path):
            os.remove(input_path)
        # if os.path.exists(output_path):
        #     os.remove(output_path)
    except Exception as e:
        print(f"Error during cleanup: {e}")

@app.get("/")
async def root():
    return {"message": "PDF to Word Converter API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
