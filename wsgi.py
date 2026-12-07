"""
BugFlow WSGI Application Entry Point
Production deployment server using Waitress or Gunicorn.
"""
import os
from app import create_app
from production_config import ProductionConfig

# Initialize application with production configuration
app = create_app(ProductionConfig)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"Starting BugFlow Production Server on port {port}...")
    try:
        from waitress import serve
        serve(app, host="0.0.0.0", port=port)
    except ImportError:
        app.run(host="0.0.0.0", port=port, debug=False)
