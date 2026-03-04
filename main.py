"""
AI Website Builder - FastAPI Backend
Production-ready application for AI-powered website generation
"""

import os
import json
import asyncio
import aiofiles
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
import httpx


# ============== CONFIGURATION ==============
class Settings:
    """Application settings"""
    # AI Configuration
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    AI_PROVIDER: str = os.getenv("AI_PROVIDER", "openai")  # "openai" or "gemini"
    
    # Model settings for large context
    OPENAI_MODEL: str = "gpt-4-turbo-preview"  # 128k context
    GEMINI_MODEL: str = "gemini-1.5-pro"  # 1M token context
    
    # File upload settings
    UPLOAD_DIR: Path = Path("static/uploads")
    MAX_FILE_SIZE: int = 5 * 1024 * 1024 * 1024  # 5GB max
    CHUNK_SIZE: int = 1024 * 1024  # 1MB chunks
    
    # Project settings
    PROJECTS_DIR: Path = Path("static/projects")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")


settings = Settings()

# Create necessary directories
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.PROJECTS_DIR.mkdir(parents=True, exist_ok=True)


# ============== LIFESPAN CONTEXT ==============
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 AI Website Builder starting up...")
    print(f"📁 Upload directory: {settings.UPLOAD_DIR}")
    print(f"📁 Projects directory: {settings.PROJECTS_DIR}")
    print(f"🤖 AI Provider: {settings.AI_PROVIDER}")
    
    yield
    
    # Shutdown
    print("🛑 AI Website Builder shutting down...")


# ============== FASTAPI APP ==============
app = FastAPI(
    title="AI Website Builder",
    description="Production-ready AI-powered website generation platform",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates
templates = Jinja2Templates(directory="templates")


# ============== PYDANTIC MODELS ==============
class WebsiteRequest(BaseModel):
    """Request model for website generation"""
    prompt: str = Field(..., min_length=10, max_length=10000)
    website_type: str = Field(default="general", description="Type of website: landing, ecommerce, blog, portfolio, etc.")
    style: str = Field(default="modern", description="Design style: modern, classic, minimal, etc.")
    color_scheme: Optional[str] = Field(default=None, description="Preferred color scheme")
    custom_css: Optional[str] = Field(default=None, description="Custom CSS if any")
    include_js: bool = Field(default=True, description="Include JavaScript interactivity")


class WebsiteResponse(BaseModel):
    """Response model for generated website"""
    success: bool
    project_id: str
    html_code: str
    css_code: str
    js_code: str
    file_size: int
    generation_time: float
    message: str


class FileUploadResponse(BaseModel):
    """Response model for file uploads"""
    success: bool
    file_id: str
    file_name: str
    file_size: int
    file_type: str
    file_path: str
    message: str


class ProjectInfo(BaseModel):
    """Project information model"""
    project_id: str
    name: str
    created_at: datetime
    files: List[Dict[str, Any]]
    preview_url: str


# ============== AI SERVICE ==============
class AIService:
    """Service for AI-powered code generation"""
    
    def __init__(self):
        self.client = None
    
    async def generate_website(self, request: WebsiteRequest) -> Dict[str, Any]:
        """Generate website code using AI"""
        start_time = datetime.now()
        
        # Build the prompt
        prompt = self._build_prompt(request)
        
        # Generate code based on provider
        if settings.AI_PROVIDER == "openai":
            result = await self._generate_openai(prompt)
        elif settings.AI_PROVIDER == "gemini":
            result = await self._generate_gemini(prompt)
        else:
            raise HTTPException(status_code=400, detail="Invalid AI provider")
        
        generation_time = (datetime.now() - start_time).total_seconds()
        
        return {
            "success": True,
            "html_code": result.get("html", ""),
            "css_code": result.get("css", ""),
            "js_code": result.get("js", ""),
            "generation_time": generation_time
        }
    
    def _build_prompt(self, request: WebsiteRequest) -> str:
        """Build the AI prompt from request"""
        return f"""You are an expert web developer. Create a complete, production-ready website based on the following requirements:

Website Type: {request.website_type}
Style: {request.style}
Color Scheme: {request.color_scheme or "auto-detect based on style"}
Custom CSS: {request.custom_css or "none"}
Include JavaScript: {request.include_js}

User Requirements:
{request.prompt}

IMPORTANT INSTRUCTIONS:
1. Generate COMPLETE, FULL-FEATURED code - not snippets
2. HTML should be production-ready with proper semantic structure
3. CSS should be modern, responsive, and well-organized
4. JavaScript should include proper interactivity and error handling
5. Use the latest web standards and best practices
6. Make it visually impressive and professional
7. Code must be able to handle up to 200,000 characters if needed
8. Include proper meta tags, SEO optimization, and accessibility

Respond in JSON format with these keys:
- "html": Complete HTML code
- "css": Complete CSS code
- "js": Complete JavaScript code (or empty string if not requested)

JSON Response:"""
    
    async def _generate_openai(self, prompt: str) -> Dict[str, str]:
        """Generate code using OpenAI API"""
        if not settings.OPENAI_API_KEY:
            # Return demo content if no API key
            return self._get_demo_content()
        
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": settings.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are an expert web developer."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.7,
                    "max_tokens": 32000  # Large token output
                }
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            return self._parse_ai_response(content)
    
    async def _generate_gemini(self, prompt: str) -> Dict[str, str]:
        """Generate code using Gemini API"""
        if not settings.GEMINI_API_KEY:
            return self._get_demo_content()
        
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent",
                headers={
                    "Content-Type": "application/json"
                },
                params={"key": settings.GEMINI_API_KEY},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {
                        "temperature": 0.7,
                        "maxOutputTokens": 32000
                    }
                }
            )
            
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=response.text)
            
            data = response.json()
            content = data["candidates"][0]["content"]["parts"][0]["text"]
            
            return self._parse_ai_response(content)
    
    def _parse_ai_response(self, content: str) -> Dict[str, str]:
        """Parse AI response to extract HTML, CSS, JS"""
        try:
            # Try to find JSON in the response
            import re
            json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
            if json_match:
                # Find the JSON object
                start = content.find('{')
                end = content.rfind('}') + 1
                if start >= 0 and end > start:
                    json_str = content[start:end]
                    data = json.loads(json_str)
                    return {
                        "html": data.get("html", ""),
                        "css": data.get("css", ""),
                        "js": data.get("js", "")
                    }
            
            # If no JSON found, return demo content
            return self._get_demo_content()
        except Exception:
            return self._get_demo_content()
    
    def _get_demo_content(self) -> Dict[str, str]:
        """Get demo content for testing"""
        return {
            "html": """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AI Generated Website</title>
    <link rel="stylesheet" href="styles.css">
</head>
<body>
    <header class="header">
        <nav class="navbar">
            <div class="logo">BrandName</div>
            <ul class="nav-links">
                <li><a href="#home">Home</a></li>
                <li><a href="#about">About</a></li>
                <li><a href="#services">Services</a></li>
                <li><a href="#contact">Contact</a></li>
            </ul>
        </nav>
    </header>
    
    <main>
        <section id="home" class="hero">
            <h1>Welcome to Your New Website</h1>
            <p>Professionally generated by AI</p>
            <button class="cta-button">Get Started</button>
        </section>
        
        <section id="about" class="about">
            <h2>About Us</h2>
            <p>Content will be generated based on your requirements.</p>
        </section>
        
        <section id="services" class="services">
            <h2>Our Services</h2>
            <div class="service-grid">
                <div class="service-card">
                    <h3>Service 1</h3>
                    <p>Description of service</p>
                </div>
                <div class="service-card">
                    <h3>Service 2</h3>
                    <p>Description of service</p>
                </div>
                <div class="service-card">
                    <h3>Service 3</h3>
                    <p>Description of service</p>
                </div>
            </div>
        </section>
        
        <section id="contact" class="contact">
            <h2>Contact Us</h2>
            <form class="contact-form">
                <input type="text" placeholder="Your Name" required>
                <input type="email" placeholder="Your Email" required>
                <textarea placeholder="Your Message" required></textarea>
                <button type="submit">Send Message</button>
            </form>
        </section>
    </main>
    
    <footer class="footer">
        <p>&copy; 2024 BrandName. All rights reserved.</p>
    </footer>
    
    <script src="script.js"></script>
</body>
</html>""",
            "css": """/* Reset and Base Styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

:root {
    --primary-color: #2563eb;
    --secondary-color: #1e40af;
    --text-color: #1f2937;
    --bg-color: #ffffff;
    --light-bg: #f3f4f6;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
    line-height: 1.6;
    color: var(--text-color);
}

/* Header Styles */
.header {
    background-color: var(--bg-color);
    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    position: fixed;
    width: 100%;
    top: 0;
    z-index: 1000;
}

.navbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1rem 2rem;
    max-width: 1200px;
    margin: 0 auto;
}

.logo {
    font-size: 1.5rem;
    font-weight: bold;
    color: var(--primary-color);
}

.nav-links {
    display: flex;
    list-style: none;
    gap: 2rem;
}

.nav-links a {
    text-decoration: none;
    color: var(--text-color);
    font-weight: 500;
    transition: color 0.3s;
}

.nav-links a:hover {
    color: var(--primary-color);
}

/* Hero Section */
.hero {
    height: 100vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    color: white;
    padding: 2rem;
}

.hero h1 {
    font-size: 3.5rem;
    margin-bottom: 1rem;
}

.hero p {
    font-size: 1.25rem;
    margin-bottom: 2rem;
}

.cta-button {
    padding: 1rem 2rem;
    font-size: 1rem;
    background-color: white;
    color: var(--primary-color);
    border: none;
    border-radius: 0.5rem;
    cursor: pointer;
    font-weight: 600;
    transition: transform 0.3s;
}

.cta-button:hover {
    transform: scale(1.05);
}

/* Section Styles */
section {
    padding: 5rem 2rem;
    max-width: 1200px;
    margin: 0 auto;
}

section h2 {
    font-size: 2.5rem;
    text-align: center;
    margin-bottom: 3rem;
}

/* Services Grid */
.service-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
    gap: 2rem;
}

.service-card {
    background: var(--light-bg);
    padding: 2rem;
    border-radius: 1rem;
    text-align: center;
    transition: transform 0.3s;
}

.service-card:hover {
    transform: translateY(-5px);
}

/* Contact Form */
.contact-form {
    display: flex;
    flex-direction: column;
    gap: 1rem;
    max-width: 600px;
    margin: 0 auto;
}

.contact-form input,
.contact-form textarea {
    padding: 1rem;
    border: 1px solid #ddd;
    border-radius: 0.5rem;
    font-size: 1rem;
}

.contact-form textarea {
    min-height: 150px;
    resize: vertical;
}

.contact-form button {
    padding: 1rem 2rem;
    background-color: var(--primary-color);
    color: white;
    border: none;
    border-radius: 0.5rem;
    cursor: pointer;
    font-size: 1rem;
    font-weight: 600;
}

.contact-form button:hover {
    background-color: var(--secondary-color);
}

/* Footer */
.footer {
    background-color: var(--text-color);
    color: white;
    text-align: center;
    padding: 2rem;
    margin-top: 3rem;
}

/* Responsive Design */
@media (max-width: 768px) {
    .hero h1 {
        font-size: 2rem;
    }
    
    .nav-links {
        display: none;
    }
    
    section {
        padding: 3rem 1rem;
    }
}""",
            "js": """// AI Generated Website JavaScript
document.addEventListener('DOMContentLoaded', function() {
    console.log('Website loaded successfully');
    
    // Smooth scrolling for navigation links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });
    
    // Navbar scroll effect
    window.addEventListener('scroll', function() {
        const header = document.querySelector('.header');
        if (window.scrollY > 50) {
            header.style.boxShadow = '0 4px 6px rgba(0,0,0,0.1)';
        } else {
            header.style.boxShadow = '0 2px 4px rgba(0,0,0,0.1)';
        }
    });
    
    // Form submission handling
    const contactForm = document.querySelector('.contact-form');
    if (contactForm) {
        contactForm.addEventListener('submit', function(e) {
            e.preventDefault();
            alert('Thank you for your message! We will get back to you soon.');
            contactForm.reset();
        });
    }
    
    // CTA button interaction
    const ctaButton = document.querySelector('.cta-button');
    if (ctaButton) {
        ctaButton.addEventListener('click', function() {
            document.querySelector('#contact').scrollIntoView({
                behavior: 'smooth'
            });
        });
    }
    
    // Add animation on scroll
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };
    
    const observer = new IntersectionObserver(function(entries) {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, observerOptions);
    
    document.querySelectorAll('.service-card').forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'opacity 0.6s, transform 0.6s';
        observer.observe(card);
    });
    
    console.log('All JavaScript initialized');
});"""
        }


ai_service = AIService()


# ============== API ROUTES ==============

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Main page"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/generate", response_model=WebsiteResponse)
async def generate_website(request: WebsiteRequest, background_tasks: BackgroundTasks):
    """Generate website code using AI"""
    try:
        # Generate code
        result = await ai_service.generate_website(request)
        
        # Create project ID
        project_id = f"project_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        project_dir = settings.PROJECTS_DIR / project_id
        project_dir.mkdir(parents=True, exist_ok=True)
        
        # Save files
        html_path = project_dir / "index.html"
        css_path = project_dir / "styles.css"
        js_path = project_dir / "script.js"
        
        async with aiofiles.open(html_path, 'w') as f:
            await f.write(result["html_code"])
        
        async with aiofiles.open(css_path, 'w') as f:
            await f.write(result["css_code"])
        
        if result["js_code"]:
            async with aiofiles.open(js_path, 'w') as f:
                await f.write(result["js_code"])
        
        # Calculate total size
        total_size = (
            len(result["html_code"].encode()) + 
            len(result["css_code"].encode()) + 
            len(result["js_code"].encode())
        )
        
        return WebsiteResponse(
            success=True,
            project_id=project_id,
            html_code=result["html_code"],
            css_code=result["css_code"],
            js_code=result["js_code"],
            file_size=total_size,
            generation_time=result["generation_time"],
            message="Website generated successfully!"
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None
):
    """Upload large files with chunked handling"""
    try:
        # Validate file
        if file.size and file.size > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Max size: {settings.MAX_FILE_SIZE / (1024**3):.1f}GB"
            )
        
        # Generate unique file ID
        file_id = f"file_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}"
        file_path = settings.UPLOAD_DIR / file_id
        
        # Handle different file sizes with chunked writing
        chunk_size = settings.CHUNK_SIZE
        
        # For very large files, use chunked upload
        if file.size and file.size > 100 * 1024 * 1024:  # > 100MB
            await _upload_large_file(file, file_path, chunk_size)
        else:
            # Regular upload
            content = await file.read()
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(content)
        
        return FileUploadResponse(
            success=True,
            file_id=file_id,
            file_name=file.filename,
            file_size=file.size or 0,
            file_type=file.content_type or "application/octet-stream",
            file_path=f"/static/uploads/{file_id}",
            message="File uploaded successfully!"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def _upload_large_file(file: UploadFile, file_path: Path, chunk_size: int):
    """Handle large file uploads in chunks"""
    async with aiofiles.open(file_path, 'wb') as f:
        while True:
            chunk = await file.read(chunk_size)
            if not chunk:
                break
            await f.write(chunk)


@app.get("/api/project/{project_id}")
async def get_project(project_id: str):
    """Get project details"""
    project_dir = settings.PROJECTS_DIR / project_id
    
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    
    files = []
    for file_path in project_dir.iterdir():
        if file_path.is_file():
            files.append({
                "name": file_path.name,
                "size": file_path.stat().st_size,
                "path": f"/static/projects/{project_id}/{file_path.name}"
            })
    
    return {
        "project_id": project_id,
        "files": files,
        "preview_url": f"/static/projects/{project_id}/index.html"
    }


@app.get("/api/preview/{project_id}")
async def get_preview(project_id: str):
    """Get HTML for preview"""
    project_dir = settings.PROJECTS_DIR / project_id
    html_path = project_dir / "index.html"
    
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    
    async with aiofiles.open(html_path, 'r') as f:
        html_content = await f.read()
    
    # Update asset paths for preview
    html_content = html_content.replace('href="styles.css"', f'href="/static/projects/{project_id}/styles.css"')
    html_content = html_content.replace('src="script.js"', f'src="/static/projects/{project_id}/script.js"')
    
    return HTMLResponse(content=html_content)


@app.get("/api/uploads")
async def list_uploads():
    """List all uploaded files"""
    files = []
    for file_path in settings.UPLOAD_DIR.iterdir():
        if file_path.is_file():
            files.append({
                "id": file_path.name,
                "name": file_path.name,
                "size": file_path.stat().st_size,
                "path": f"/static/uploads/{file_path.name}"
            })
    return {"files": files}


@app.delete("/api/project/{project_id}")
async def delete_project(project_id: str):
    """Delete a project"""
    import shutil
    project_dir = settings.PROJECTS_DIR / project_id
    
    if not project_dir.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    
    shutil.rmtree(project_dir)
    return {"success": True, "message": "Project deleted"}


# ============== HEALTH CHECK ==============
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "ai_provider": settings.AI_PROVIDER,
        "max_file_size": f"{settings.MAX_FILE_SIZE / (1024**3):.1f}GB"
    }


# ============== RUN APPLICATION ==============
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
