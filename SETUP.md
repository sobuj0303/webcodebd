# AI Website Builder - Complete Setup Guide

A production-ready AI-powered website generation platform built with FastAPI (Python) and modern frontend technologies.

## 📁 Project Structure

```
noWork/
├── main.py                    # FastAPI application entry point
├── requirements.txt           # Python dependencies
├── templates/
│   └── index.html            # Main frontend application
├── static/
│   ├── css/                  # Custom CSS files
│   ├── js/                   # JavaScript files
│   ├── uploads/              # Uploaded media files (up to 5GB)
│   └── projects/             # Generated website projects
├── app/
│   ├── api/                  # API route handlers
│   ├── core/                 # Core application logic
│   ├── models/               # Data models
│   ├── services/             # Business logic services
│   └── utils/                # Utility functions
└── SETUP.md                  # This file
```

## 🚀 Features

1. **Massive AI Code Generation** - Up to 200,000 characters per response
2. **Monaco Code Editor** - Professional syntax-highlighted code viewer
3. **1-Click Copy** - Instantly copy generated code
4. **GB-Scale File Upload** - Handle files up to 5GB with chunked uploads
5. **Live Preview** - Real-time iframe preview of generated websites
6. **Multiple AI Providers** - Support for OpenAI and Google Gemini

## 🛠️ Installation

### Prerequisites

- Python 3.10 or higher
- pip or uv package manager
- OpenAI API Key (optional, demo mode available)

### Step 1: Create Virtual Environment

```bash
# Using venv
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# OR using uv
uv venv
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables

Create a `.env` file in the project root:

```env
# Required for AI generation (leave empty for demo mode)
OPENAI_API_KEY=your_openai_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here

# AI Provider (openai or gemini)
AI_PROVIDER=openai

# Optional: Change secret key
SECRET_KEY=your-secret-key-here
```

### Step 4: Run the Application

```bash
# Development mode
python main.py

# OR with uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Step 5: Access the Application

Open your browser and navigate to:
```
http://localhost:8000
```

## 📖 Usage Guide

### 1. Generate a Website

1. Enter a detailed description of your website in the text area
2. Select website type (Landing, E-commerce, Blog, etc.)
3. Choose style (Modern, Classic, Minimal, etc.)
4. Optionally set color scheme
5. Click "Generate Website"

### 2. View Generated Code

- Use tabs to switch between HTML, CSS, and JavaScript
- Click "Copy" to copy all code to clipboard
- Click "Download" to save individual files

### 3. Live Preview

- The preview panel shows a live rendering of your website
- Use device icons to switch between desktop/tablet/mobile views
- Click "Refresh" to update the preview

### 4. Upload Media Files

1. Drag & drop files or click to browse
2. Supports images, videos, PDFs up to 5GB
3. Uploaded files appear in the gallery below

### 5. Save & Manage Projects

- All generated websites are automatically saved
- View previous projects in the "Generated Projects" section
- Load, preview, or delete projects as needed

## 🔧 API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Main application page |
| `/api/generate` | POST | Generate website code |
| `/api/upload` | POST | Upload large file |
| `/api/project/{id}` | GET | Get project details |
| `/api/preview/{id}` | GET | Get preview HTML |
| `/api/uploads` | GET | List uploaded files |
| `/health` | GET | Health check |

## 🐳 Docker Deployment (Optional)

Create a `Dockerfile`:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Build and run:

```bash
docker build -t ai-website-builder .
docker run -p 8000:8000 -v ./static:/app/static ai-website-builder
```

## ⚙️ Configuration Options

### File Upload Settings (in main.py)

```python
# Max file size: 5GB
MAX_FILE_SIZE: int = 5 * 1024 * 1024 * 1024

# Chunk size for large files: 1MB
CHUNK_SIZE: int = 1024 * 1024
```

### AI Settings

- **OpenAI Model**: GPT-4 Turbo (128k context)
- **Gemini Model**: Gemini 1.5 Pro (1M token context)

## 🔒 Security Notes

1. Change the `SECRET_KEY` in production
2. Restrict CORS origins in production
3. Implement authentication for production use
4. Use HTTPS in production
5. Set up proper file storage (S3, Azure Blob, etc.)

## 📝 Troubleshooting

### Issue: Monaco Editor not loading
- Check internet connection for CDN
- Ensure port 8000 is not in use

### Issue: File upload failing
- Check file size limit (5GB max)
- Ensure `/static/uploads` directory exists and is writable

### Issue: AI generation not working
- Add your API key in Settings modal
- Check API key has sufficient credits

## 📄 License

MIT License

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
