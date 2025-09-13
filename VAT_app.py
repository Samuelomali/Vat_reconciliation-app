import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import pandas as pd
import msal
from tkinterdnd2 import DND_FILES, TkinterDnD
import tkinterdnd2 as tkdnd
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
import requests
import os, ast
import threading
from time import sleep
import time
import traceback
from PIL import Image, ImageTk
import sys
import webbrowser
from urllib.parse import urlparse, parse_qs
import http.server
import socketserver
from threading import Thread
import socket
from dotenv import load_dotenv
from datetime import datetime

# Timeout Handler Class
class AppTimeoutHandler:
    def __init__(self, timeout_minutes=30, check_interval=60):
        """
        Initialize timeout handler
        
        Args:
            timeout_minutes (int): Minutes of inactivity before timeout
            check_interval (int): Seconds between activity checks
        """
        self.timeout_seconds = timeout_minutes * 60
        self.check_interval = check_interval
        self.last_activity = time.time()
        self.is_uploading = False
        self.timeout_thread = None
        self.running = True
        
    def reset_activity(self):
        """Reset the activity timer - call this on any user interaction"""
        self.last_activity = time.time()
        
    def set_uploading_status(self, status):
        """Set uploading status - prevents timeout during uploads"""
        self.is_uploading = status
        if status:
            self.reset_activity()  # Reset timer when upload starts
            
    def _check_timeout(self):
        """Internal method to check for timeout conditions"""
        while self.running:
            current_time = time.time()
            inactive_time = current_time - self.last_activity
            
            # Don't timeout if uploading to dataverse
            if not self.is_uploading and inactive_time >= self.timeout_seconds:
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] App timeout: {inactive_time/60:.1f} minutes of inactivity")
                self._cleanup_and_exit()
                break
                
            time.sleep(self.check_interval)
    
    def _cleanup_and_exit(self):
        """Cleanup resources and exit application"""
        print("Performing cleanup before exit...")
        self.stop()
        os._exit(0)  # Force exit for tkinter apps
    
    def start_monitoring(self):
        """Start the timeout monitoring in a background thread"""
        if self.timeout_thread is None or not self.timeout_thread.is_alive():
            self.running = True
            self.timeout_thread = threading.Thread(target=self._check_timeout, daemon=True)
            self.timeout_thread.start()
            print(f"Timeout monitoring started: {self.timeout_seconds/60} minute timeout")
    
    def stop(self):
        """Stop the timeout monitoring"""
        self.running = False
        if (self.timeout_thread and 
            self.timeout_thread.is_alive() and 
            threading.current_thread() != self.timeout_thread):
            self.timeout_thread.join(timeout=1)

# Global timeout handler instance
timeout_handler = None

# # Splash screen window
# def close_splash():
#     progress.stop() # Stop the animation first
#     splash.destroy() # Then destroy the splash window 

# splash = tk.Tk()
# splash.overrideredirect(True)  # Remove window borders
# splash.configure(bg="#e3e3e3")
# splash.geometry("400x60+500+300")  # Wide and short

# # Add label or progress bar
# label = tk.Label(splash, text="Loading...", font=("Segoe UI", 12), bg="#e3e3e3", fg="#333333")
# label.pack(pady=10)

# progress = ttk.Progressbar(splash, mode='indeterminate', length=1000)
# progress.pack(fill="x")
# progress.pack(pady=5)
# progress.start()

# splash.after(2500, close_splash)
# splash.mainloop()

def create_splash_screen():
    """Create and display a beautiful splash screen with loading animation."""
    
    def close_splash():
        """Gracefully close the splash screen."""
        progress.stop()  # Stop the animation first
        splash.destroy()  # Then destroy the splash window
    
    # Initialize splash window
    splash = tk.Tk()
    splash.title("Loading")
    splash.overrideredirect(True)  # Remove window borders for clean look
    
    # Styling configuration
    BACKGROUND_COLOR = "#1a2421"  # Modern dark blue-gray
    TEXT_COLOR = "#ecf0f1"        # Light gray text
    ACCENT_COLOR = "#3498db"      # Blue accent
    
    splash.configure(bg=BACKGROUND_COLOR)
    
    # Center the splash screen on screen
    window_width, window_height = 450, 120
    screen_width = splash.winfo_screenwidth()
    screen_height = splash.winfo_screenheight()
    x = (screen_width - window_width) // 2
    y = (screen_height - window_height) // 2
    splash.geometry(f"{window_width}x{window_height}+{x}+{y}")
    
    # Add subtle shadow effect with frame
    shadow_frame = tk.Frame(splash, bg="#1a252f", relief="flat")
    shadow_frame.place(x=3, y=3, relwidth=1, relheight=1)
    
    main_frame = tk.Frame(splash, bg=BACKGROUND_COLOR, relief="flat", bd=1)
    main_frame.place(x=0, y=0, relwidth=1, relheight=1)
    
    # Application title/brand
    title_label = tk.Label(
        main_frame, 
        text="ELFS VAT Reconciliation App", 
        font=("Segoe UI", 16, "bold"), 
        bg=BACKGROUND_COLOR, 
        fg=TEXT_COLOR
    )
    title_label.pack(pady=(20, 5))
    
    # Loading status text
    status_label = tk.Label(
        main_frame, 
        text="Loading components...", 
        font=("Segoe UI", 10), 
        bg=BACKGROUND_COLOR, 
        fg="#95a5a6"
    )
    status_label.pack(pady=(0, 15))
    
    # Styled progress bar container
    progress_frame = tk.Frame(main_frame, bg=BACKGROUND_COLOR)
    progress_frame.pack(fill="x", padx=40, pady=(0, 20))
    
    # Configure progress bar style
    style = ttk.Style()
    style.theme_use('clam')
    style.configure(
        "Custom.Horizontal.TProgressbar",
        troughcolor="#34495e",
        background=ACCENT_COLOR,
        lightcolor=ACCENT_COLOR,
        darkcolor=ACCENT_COLOR,
        borderwidth=0,
        relief="flat"
    )
    
    # Create progress bar
    progress = ttk.Progressbar(
        progress_frame, 
        mode='indeterminate', 
        length=370,
        style="Custom.Horizontal.TProgressbar"
    )
    progress.pack()
    progress.start(10)  # Smooth animation speed
    
    # Auto-close after delay
    splash.after(2500, close_splash)
    
    # Keep splash on top and focused
    splash.attributes('-topmost', True)
    splash.focus_force()
    
    return splash

# Create and run the splash screen
if __name__ == "__main__":
    splash = create_splash_screen()
    splash.mainloop()

# Creating a path for pyinstaller 
load_dotenv()
def get_resource_path(relative_path):
    """Get absolute path to resource, works for dev and for PyInstaller"""
    try:
        # PyInstaller creates a temp folder and stores path in _MEIPASS
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    
    return os.path.join(base_path, relative_path)

# Load environment variables from bundled .env file
env_path = get_resource_path('.env')
load_dotenv(env_path)

# ----- Dataverse Auth Config -----

# Get each environment variable separately for security reasons 
CLIENT_SECRET = os.getenv('CLIENT_SECRET')
TENANT_ID = os.getenv('TENANT_ID')
CLIENT_ID = os.getenv('CLIENT_ID')
RESOURCE = os.getenv('RESOURCE')
AUTHORITY_URL = f"https://login.microsoftonline.com/{TENANT_ID}"
#AUTHORITY_URL = os.getenv("AUTHORITY_URL")
TABLE_NAME = 'cr352_vatreconapps'
AUTHORITY = AUTHORITY_URL
SCOPE = [f"{RESOURCE}/.default"]


# User authentication config
USER_CLIENT_ID = os.getenv('CLIENT_ID')
USER_SCOPES = ["https://graph.microsoft.com/User.Read"] 
REDIRECT_URL = "https://localhost:8080/callback"

f"TENANT_ID: {TENANT_ID}"
f"CLIENT_ID: {CLIENT_ID}"
f"AUTHORITY: {AUTHORITY}"
f"REDIRECT_URL: {REDIRECT_URL}"

# Global variables for user authentication
current_user = None
auth_code = None
auth_server = None

class AuthCallbackHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        global auth_code, timeout_handler
        if timeout_handler:
            timeout_handler.reset_activity()
            
        if self.path.startswith('/callback'):
            parsed_url = urlparse(self.path)
            query_params = parse_qs(parsed_url.query)
            if 'code' in query_params:
                auth_code = query_params['code'][0]
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                # Enhanced HTML with ELFS logo styling
                html_content = '''
                <!DOCTYPE html>
                <html lang="en">
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                    <title>Authentication Successful - ELFS Business Services</title>
                    <style>
                        body {
                            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                            margin: 0;
                            padding: 0;
                            background: linear-gradient(135deg, #0078d4 0%, #106ebe 100%);
                            display: flex;
                            justify-content: center;
                            align-items: center;
                            min-height: 100vh;
                            color: white;
                        }
                        .container {
                            background: white;
                            border-radius: 15px;
                            padding: 40px;
                            text-align: center;
                            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                            max-width: 500px;
                            width: 90%;
                        }
                        .logo {
                            width: 120px;
                            height: 120px;
                            margin: 0 auto 20px;
                            background: url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMTIwIiBoZWlnaHQ9IjEyMCIgdmlld0JveD0iMCAwIDEyMCAxMjAiIGZpbGw9Im5vbmUiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+CjxjaXJjbGUgY3g9IjMwIiBjeT0iMzAiIHI9IjI1IiBmaWxsPSIjMDA5Njg4Ii8+CjxjaXJjbGUgY3g9IjcwIiBjeT0iMzAiIHI9IjI1IiBmaWxsPSIjMDA3OGQ0Ii8+CjxjaXJjbGUgY3g9IjUwIiBjeT0iNjAiIHI9IjI1IiBmaWxsPSIjNGNhZjUwIi8+CjxyZWN0IHg9IjIwIiB5PSI4NSIgd2lkdGg9IjgwIiBoZWlnaHQ9IjIwIiBmaWxsPSIjMDA3OGQ0Ii8+Cjx0ZXh0IHg9IjYwIiB5PSI5OCIgZm9udC1mYW1pbHk9IkFyaWFsLCBzYW5zLXNlcmlmIiBmb250LXNpemU9IjE0IiBmb250LXdlaWdodD0iYm9sZCIgZmlsbD0id2hpdGUiIHRleHQtYW5jaG9yPSJtaWRkbGUiPkVMRlM8L3RleHQ+Cjx0ZXh0IHg9IjYwIiB5PSIxMTUiIGZvbnQtZmFtaWx5PSJBcmlhbCwgc2Fucy1zZXJpZiIgZm9udC1zaXplPSI4IiBmaWxsPSIjMDA3OGQ0IiB0ZXh0LWFuY2hvcj0ibWlkZGxlIj5CdXNpbmVzcyBTZXJ2aWNlczwvdGV4dD4KPC9zdmc+') no-repeat center;
                            background-size: contain;
                            background-size: contain;
                        }
                        h1 {
                            color: #00b894;
                            margin: 20px 0;
                            font-size: 28px;
                            font-weight: 300;
                        }
                        .success-icon {
                            font-size: 48px;
                            color: #00b894;
                            margin: 20px 0;
                        }
                        p {
                            color: #666;
                            font-size: 16px;
                            line-height: 1.5;
                            margin: 15px 0;
                        }
                        .app-name {
                            color: #0078d4;
                            font-weight: 600;
                            font-size: 18px;
                            margin-top: 20px;
                        }
                        .spinner {
                            border: 3px solid #f3f3f3;
                            border-top: 3px solid #0078d4;
                            border-radius: 50%;
                            width: 30px;
                            height: 30px;
                            animation: spin 1s linear infinite;
                            margin: 20px auto;
                        }
                        @keyframes spin {
                            0% { transform: rotate(0deg); }
                            100% { transform: rotate(360deg); }
                        }
                        .footer {
                            margin-top: 30px;
                            padding-top: 20px;
                            border-top: 1px solid #eee;
                            color: #999;
                            font-size: 12px;
                        }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="logo"></div>
                        <div class="success-icon">✓</div>
                        <h1>Authentication Successful!</h1>
                        <p>You have successfully logged in to the</p>
                        <div class="app-name">Financial VAT Reconciliation Tool</div>
                        <div class="footer">
                            NHS ELFS Business Services<br>
                            Secure Authentication System
                        </div>
                    </div>
                    <script>
                        setTimeout(function(){
                            window.close();
                        }, 3000);
                    </script>
                </body>
                </html>
                '''
                self.wfile.write(html_content.encode('utf-8'))
            else:
                auth_code = "ERROR"
                self.send_response(400)
                self.send_header('Content-type', 'text/html')
                self.end_headers()
                
                # Error page with ELFS styling
                error_html = '''
                <!DOCTYPE html>
                <html lang="en">
                <head>
                    <meta charset="UTF-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1.0">
                    <title>Authentication Failed - ELFS Business Services</title>
                    <style>
                        body {
                            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                            margin: 0;
                            padding: 0;
                            background: linear-gradient(135deg, #d32f2f 0%, #c62828 100%);
                            display: flex;
                            justify-content: center;
                            align-items: center;
                            min-height: 100vh;
                            color: white;
                        }
                        .container {
                            background: white;
                            border-radius: 15px;
                            padding: 40px;
                            text-align: center;
                            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
                            max-width: 500px;
                            width: 90%;
                        }
                        h1 {
                            color: #d32f2f;
                            margin: 20px 0;
                            font-size: 28px;
                        }
                        .error-icon {
                            font-size: 48px;
                            color: #d32f2f;
                            margin: 20px 0;
                        }
                        p {
                            color: #666;
                            font-size: 16px;
                            line-height: 1.5;
                        }
                    </style>
                </head>
                <body>
                    <div class="container">
                        <div class="error-icon">✗</div>
                        <h1>Authentication Failed!</h1>
                        <p>Please close this window and try again.</p>
                    </div>
                    <script>
                        setTimeout(function(){
                            window.close();
                        }, 3000);
                    </script>
                </body>
                </html>
                '''
                self.wfile.write(error_html.encode('utf-8'))
        elif self.path.startswith('/favicon.ico'):
            # Handle favicon requests to avoid 404 errors
            self.send_response(204)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()
    
    def log_message(self, format, *args):
        # Suppress server log messages
        pass

def find_free_port():
    """Find a free port to use for the callback server"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        s.listen(1)
        port = s.getsockname()[1]
    return port

def authenticate_user():
    """Authenticate user with Microsoft account"""
    global current_user, auth_code, auth_server
    
    # Reset auth_code
    auth_code = None
    
    # Find a free port for callback
    port = find_free_port()
    redirect_uri = f"http://localhost:{port}/callback"
    
    # Create MSAL public client app for user authentication
    app = msal.PublicClientApplication(
        USER_CLIENT_ID,
        authority=AUTHORITY
    )
    
    # Check for cached token first
    accounts = app.get_accounts()
    if accounts:
        # Try to get token silently
        result = app.acquire_token_silent(USER_SCOPES, account=accounts[0])
        if result and "access_token" in result:
            # Get user info from cached token
            headers = {'Authorization': f'Bearer {result["access_token"]}'}
            user_response = requests.get('https://graph.microsoft.com/v1.0/me', headers=headers)
            
            if user_response.status_code == 200:
                user_info = user_response.json()
                current_user = {
                    'name': user_info.get('displayName', ''),
                    'email': user_info.get('mail') or user_info.get('userPrincipalName', ''),
                    'id': user_info.get('id', '')
                }
                return current_user
    
    # Start callback server in background
    auth_server = socketserver.TCPServer(("", port), AuthCallbackHandler)
    server_thread = Thread(target=auth_server.serve_forever, daemon=True)
    server_thread.start()
    
    try:
        # Get authorization URL for interactive login
        auth_url = app.get_authorization_request_url(
            scopes=USER_SCOPES,
            redirect_uri=redirect_uri
        )
        
        # Open browser for authentication
        webbrowser.open(auth_url)
        
        # Wait for callback (with timeout)
        timeout_counter = 0
        while auth_code is None and timeout_counter < 60:  # 60 seconds timeout
            sleep(1)
            timeout_counter += 1
        
        if auth_code is None:
            raise Exception("Authentication timeout. Please try again.")
        
        if auth_code == "ERROR":
            raise Exception("Authentication failed. Please try again.")
        
        # Give server a moment to finish serving the response
        sleep(1)
        
        # Exchange code for token
        result = app.acquire_token_by_authorization_code(
            auth_code,
            scopes=USER_SCOPES,
            redirect_uri=redirect_uri
        )
        
        if "access_token" in result:
            # Get user info from Graph API
            headers = {'Authorization': f'Bearer {result["access_token"]}'}
            user_response = requests.get('https://graph.microsoft.com/v1.0/me', headers=headers)
            
            if user_response.status_code == 200:
                user_info = user_response.json()
                current_user = {
                    'name': user_info.get('displayName', ''),
                    'email': user_info.get('mail') or user_info.get('userPrincipalName', ''),
                    'id': user_info.get('id', '')
                }
                return current_user
            else:
                raise Exception(f"Failed to get user information: {user_response.status_code} - {user_response.text}")
        else:
            error_desc = result.get('error_description', 'Unknown error')
            error_code = result.get('error', 'Unknown')
            raise Exception(f"Failed to acquire token: {error_code} - {error_desc}")
    
    finally:
        # Force server shutdown
        if auth_server:
            try:
                # Force shutdown in a separate thread to avoid blocking
                def force_shutdown():
                    try:
                        auth_server.shutdown()
                        auth_server.server_close()
                    except:
                        pass
                
                shutdown_thread = Thread(target=force_shutdown, daemon=True)
                shutdown_thread.start()
                shutdown_thread.join(timeout=2)  # Wait max 2 seconds for shutdown
            except:
                pass
        auth_code = None
        auth_server = None

def get_access_token():
    """Get service account access token for Dataverse operations"""
    app = msal.ConfidentialClientApplication(
        CLIENT_ID,
        authority=AUTHORITY,
        client_credential=CLIENT_SECRET
    )
    token = app.acquire_token_for_client(scopes=SCOPE)
    if "access_token" in token:
        return token['access_token']
    else:
        raise Exception("Failed to acquire token: " + str(token))

# RATE-LIMITED SMART UPLOAD FUNCTIONS
import queue
from threading import Lock, Event
import json

class RateLimitManager:
    """Manages Dataverse API rate limits intelligently"""
    
    def __init__(self, requests_per_window=7500, window_seconds=300):
        self.requests_per_window = requests_per_window  # Conservative limit
        self.window_seconds = window_seconds
        self.request_times = []
        self.lock = Lock()
        self.pause_event = Event()
        self.pause_event.set()  # Initially allow requests
        
    def can_make_request(self):
        """Check if we can make a request without hitting rate limits"""
        with self.lock:
            current_time = time.time()
            # Remove requests older than window
            self.request_times = [t for t in self.request_times if current_time - t < self.window_seconds]
            
            return len(self.request_times) < self.requests_per_window
    
    def record_request(self):
        """Record that we made a request"""
        with self.lock:
            self.request_times.append(time.time())
    
    def handle_rate_limit_error(self, retry_after=None):
        """Handle rate limit error by pausing requests"""
        print(f"Rate limit hit! Pausing uploads...")
        self.pause_event.clear()
        
        # Use Retry-After header if provided, otherwise use calculated delay
        if retry_after:
            delay = int(retry_after)
        else:
            # Calculate delay based on oldest request
            with self.lock:
                if self.request_times:
                    oldest_request = min(self.request_times)
                    delay = max(60, self.window_seconds - (time.time() - oldest_request))
                else:
                    delay = 60
        
        print(f"Waiting {delay} seconds for rate limit reset...")
        
        def resume_after_delay():
            time.sleep(delay)
            with self.lock:
                self.request_times.clear()  # Clear old requests
            self.pause_event.set()
            print("Rate limit reset - resuming uploads")
        
        threading.Thread(target=resume_after_delay, daemon=True).start()
    
    def wait_if_needed(self):
        """Wait if we're currently rate limited"""
        if not self.pause_event.is_set():
            print("Waiting for rate limit reset...")
            self.pause_event.wait()

# Global rate limit manager
rate_limiter = RateLimitManager()

def upload_batch_to_dataverse(batch_records, token, table_name, resource_url):
    """Upload a batch of records using OData batch operations"""
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'multipart/mixed; boundary=batch_boundary',
        'OData-MaxVersion': '4.0',
        'OData-Version': '4.0'
    }
    
    # Build batch request body
    batch_body = "--batch_boundary\r\n"
    batch_body += "Content-Type: multipart/mixed; boundary=changeset_boundary\r\n\r\n"
    
    for i, record in enumerate(batch_records):
        batch_body += f"--changeset_boundary\r\n"
        batch_body += "Content-Type: application/http\r\n"
        batch_body += "Content-Transfer-Encoding: binary\r\n"
        batch_body += f"Content-ID: {i + 1}\r\n\r\n"
        batch_body += f"POST {resource_url}/api/data/v9.1/{table_name} HTTP/1.1\r\n"
        batch_body += "Content-Type: application/json\r\n\r\n"
        batch_body += json.dumps(record) + "\r\n"
    
    batch_body += "--changeset_boundary--\r\n"
    batch_body += "--batch_boundary--\r\n"
    
    url = f"{resource_url}/api/data/v9.1/$batch"
    
    try:
        response = requests.post(url, headers=headers, data=batch_body, timeout=60)
        
        if response.status_code == 429:
            retry_after = response.headers.get('Retry-After')
            return {'success': False, 'rate_limited': True, 'retry_after': retry_after, 'batch_size': len(batch_records)}
        
        if response.status_code == 200:
            # Parse batch response to check individual record success
            # For simplicity, assume all succeeded if batch succeeded
            return {'success': True, 'uploaded_count': len(batch_records)}
        else:
            return {'success': False, 'error': f"HTTP {response.status_code}: {response.text}", 'batch_size': len(batch_records)}
            
    except requests.exceptions.Timeout:
        return {'success': False, 'error': "Batch request timeout", 'batch_size': len(batch_records)}
    except Exception as e:
        return {'success': False, 'error': str(e), 'batch_size': len(batch_records)}

def upload_single_record_with_rate_limiting(record_data, token, table_name, resource_url, max_retries=3):
    """Upload a single record with intelligent rate limiting and retry logic"""
    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
        'OData-MaxVersion': '4.0',
        'OData-Version': '4.0',
        'Accept': 'application/json'
    }
    
    url = f"{resource_url}/api/data/v9.1/{table_name}"
    
    for attempt in range(max_retries):
        try:
            # Wait if we're rate limited
            rate_limiter.wait_if_needed()
            
            # Check if we can make request
            if not rate_limiter.can_make_request():
                print("Approaching rate limit - brief pause...")
                time.sleep(2)
                continue
            
            # Make the request
            response = requests.post(url, headers=headers, json=record_data, timeout=30)
            rate_limiter.record_request()
            
            if response.status_code == 429:
                # Rate limited - handle it
                retry_after = response.headers.get('Retry-After')
                rate_limiter.handle_rate_limit_error(retry_after)
                continue
            
            if response.status_code in (200, 201, 204):
                return {'success': True}
            else:
                return {
                    'success': False, 
                    'error': f"HTTP {response.status_code}: {response.text}",
                    'record': record_data.get('cr352_ourreference', 'Unknown')
                }
                
        except requests.exceptions.Timeout:
            if attempt == max_retries - 1:
                return {
                    'success': False, 
                    'error': "Request timeout after retries",
                    'record': record_data.get('cr352_ourreference', 'Unknown')
                }
            time.sleep(2 ** attempt)  # Exponential backoff
            
        except Exception as e:
            if attempt == max_retries - 1:
                return {
                    'success': False, 
                    'error': str(e),
                    'record': record_data.get('cr352_ourreference', 'Unknown')
                }
            time.sleep(1)
    
    return {'success': False, 'error': 'Max retries exceeded', 'record': record_data.get('cr352_ourreference', 'Unknown')}

def upload_to_dataverse_smart(dataframe, status, trust_name, table_name, user_email, 
                             update_callback=None, max_workers=8, batch_size=50):
    """
    Smart upload to Dataverse with rate limiting, batching, and retry logic
    
    Args:
        dataframe: DataFrame to upload
        status: Status string (Overpaid/Underpaid)  
        trust_name: Trust name
        table_name: Dataverse table name
        user_email: User email
        update_callback: Progress callback function
        max_workers: Maximum concurrent threads (reduced to 8 for rate limiting)
        batch_size: Records per batch for batch operations
    """
    print(f"Starting SMART RATE-LIMITED upload of {len(dataframe)} {status} records")
    print(f"   Batch size: {batch_size}, Workers: {max_workers}")
    
    # Get token once for all uploads
    token = get_access_token()
    
    # Prepare all records
    records_to_upload = []
    for _, row in dataframe.iterrows():
        payload = {
            "cr352_actclevel9activitycode": str(row.get("9ACTC - Level 9 Activity Code", "")),
            "cr352_anlevel9accountname": str(row.get("9AN - Level 9 Account Name", "")),
            "cr352_ccclevel9costcentrecode": str(row.get("9CCC - Level 9 Cost Centre Code", "")),
            "cr352_jclevel9jobcode": str(row.get("9JC - Level 9 Job Code", "")),
            "cr352_image": str(row.get("Image", "")),
            "cr352_nettamount": float(row.get("Nett Amount", 0)),
            "cr352_ourreference": str(row.get("Our Reference", "")),
            "cr352_postingdate": str(row.get("Posting Date", "")),
            "cr352_suppliercode": str(row.get("Supplier Code", "")),
            "cr352_transactiondate": str(row.get("Transaction Date", "")),
            "cr352_transactionreference": str(row.get("Transaction Reference", "")),
            "cr352_theirreference": str(row.get("Their Reference", "")),
            "cr352_vatcode": str(row.get("VAT Code", "")),
            "cr352_suppliername": str(row.get("Supplier Name", "")),
            "cr352_grossamount": float(row.get("Gross Amount", 0)),
            "cr352_analysedvat": float(row.get("Analysed VAT", 0)),
            "cr352_aclevel9accountcode": str(row.get("9AC - Level 9 Account Code", "")),
            "cr352_transactionstatus": status,
            "cr352_trustname": trust_name,
            "cr352_uploadedby": user_email
        }
        records_to_upload.append(payload)
    
    # Try batch upload first for better performance
    completed = 0
    failed_uploads = []
    start_time = time.time()
    
    print(f"Attempting batch upload in chunks of {batch_size}...")
    
    # Create batches
    batches = [records_to_upload[i:i+batch_size] for i in range(0, len(records_to_upload), batch_size)]
    batch_successful = True
    
    # Try batch upload
    for batch_idx, batch in enumerate(batches):
        rate_limiter.wait_if_needed()
        
        result = upload_batch_to_dataverse(batch, token, table_name, RESOURCE)
        
        if result.get('success'):
            completed += result['uploaded_count']
            print(f"Batch {batch_idx + 1}/{len(batches)} uploaded successfully ({result['uploaded_count']} records)")
        elif result.get('rate_limited'):
            print(f"Batch upload hit rate limit - switching to individual record mode")
            rate_limiter.handle_rate_limit_error(result.get('retry_after'))
            batch_successful = False
            break
        else:
            print(f"Batch {batch_idx + 1} failed: {result.get('error', 'Unknown error')}")
            batch_successful = False
            break
        
        # Update progress
        if update_callback:
            update_callback(completed, len(dataframe))
        
        # Brief pause between batches
        time.sleep(0.5)
    
    # If batch upload failed, fall back to individual record upload with smart rate limiting
    if not batch_successful or completed < len(dataframe):
        print(f"Falling back to individual record upload for remaining {len(dataframe) - completed} records...")
        
        # Get remaining records to upload
        remaining_records = records_to_upload[completed:]
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit remaining upload tasks
            future_to_record = {
                executor.submit(upload_single_record_with_rate_limiting, record, token, table_name, RESOURCE): record
                for record in remaining_records
            }
            
            # Process completed uploads
            for future in as_completed(future_to_record):
                result = future.result()
                completed += 1
                
                if not result['success']:
                    failed_uploads.append(result)
                    print(f"Record failed: {result.get('error', 'Unknown error')}")
                
                # Update progress callback
                if update_callback:
                    update_callback(completed, len(dataframe))
                
                # Progress logging every 25 uploads or at completion
                if completed % 25 == 0 or completed == len(dataframe):
                    elapsed = time.time() - start_time
                    rate = completed / elapsed if elapsed > 0 else 0
                    print(f"Progress: {completed}/{len(dataframe)} ({completed/len(dataframe)*100:.1f}%) - "
                          f"Rate: {rate:.1f} uploads/sec")
    
    total_time = time.time() - start_time
    success_count = completed - len(failed_uploads)
    
    print(f"{status} upload completed: {success_count}/{len(dataframe)} successful in {total_time:.1f}s")
    if total_time > 0:
        print(f"Average rate: {len(dataframe)/total_time:.1f} uploads/second")
    
    if failed_uploads:
        print(f" {len(failed_uploads)} uploads failed:")
        for failure in failed_uploads[:3]:  # Show first 3 failures
            print(f"   - Record {failure.get('record', 'Unknown')}: {failure['error']}")
        if len(failed_uploads) > 3:
            print(f"   - ... and {len(failed_uploads)-3} more failures")
    
    return success_count, failed_uploads
    """
    Ultra-fast concurrent upload to Dataverse
    
    Args:
        dataframe: DataFrame to upload
        status: Status string (Overpaid/Underpaid)  
        trust_name: Trust name
        table_name: Dataverse table name
        user_email: User email
        update_callback: Progress callback function
        max_workers: Maximum concurrent threads (default 20 for optimal speed)
    """
    print(f"Starting CONCURRENT upload of {len(dataframe)} {status} records with {max_workers} workers")
    
    # Get token once for all uploads
    token = get_access_token()
    
    # Prepare all records
    records_to_upload = []
    for _, row in dataframe.iterrows():
        payload = {
            "cr352_actclevel9activitycode": str(row.get("9ACTC - Level 9 Activity Code", "")),
            "cr352_anlevel9accountname": str(row.get("9AN - Level 9 Account Name", "")),
            "cr352_ccclevel9costcentrecode": str(row.get("9CCC - Level 9 Cost Centre Code", "")),
            "cr352_jclevel9jobcode": str(row.get("9JC - Level 9 Job Code", "")),
            "cr352_image": str(row.get("Image", "")),
            "cr352_nettamount": float(row.get("Nett Amount", 0)),
            "cr352_ourreference": str(row.get("Our Reference", "")),
            "cr352_postingdate": str(row.get("Posting Date", "")),
            "cr352_suppliercode": str(row.get("Supplier Code", "")),
            "cr352_transactiondate": str(row.get("Transaction Date", "")),
            "cr352_transactionreference": str(row.get("Transaction Reference", "")),
            "cr352_theirreference": str(row.get("Their Reference", "")),
            "cr352_vatcode": str(row.get("VAT Code", "")),
            "cr352_suppliername": str(row.get("Supplier Name", "")),
            "cr352_grossamount": float(row.get("Gross Amount", 0)),
            "cr352_analysedvat": float(row.get("Analysed VAT", 0)),
            "cr352_aclevel9accountcode": str(row.get("9AC - Level 9 Account Code", "")),
            "cr352_transactionstatus": status,
            "cr352_trustname": trust_name,
            "cr352_uploadedby": user_email
        }
        records_to_upload.append(payload)
    
    # Execute concurrent uploads
    completed = 0
    failed_uploads = []
    
    start_time = time.time()
    
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        # Submit all upload tasks
        future_to_record = {
            executor.submit(upload_single_record, record, token, table_name, RESOURCE): record
            for record in records_to_upload
        }
        
        # Process completed uploads
        for future in as_completed(future_to_record):
            result = future.result()
            completed += 1
            
            if not result['success']:
                failed_uploads.append(result)
                print(f"Upload failed: {result['error']}")
            
            # Update progress callback
            if update_callback:
                update_callback(completed, len(dataframe))
            
            # Progress logging every 50 uploads or at completion
            if completed % 50 == 0 or completed == len(dataframe):
                elapsed = time.time() - start_time
                rate = completed / elapsed if elapsed > 0 else 0
                print(f"Progress: {completed}/{len(dataframe)} ({completed/len(dataframe)*100:.1f}%) - "
                      f"Rate: {rate:.1f} uploads/sec")
    
    total_time = time.time() - start_time
    success_count = completed - len(failed_uploads)
    
    print(f"{status} upload completed: {success_count}/{len(dataframe)} successful in {total_time:.1f}s")
    print(f"Average rate: {len(dataframe)/total_time:.1f} uploads/second")
    
    if failed_uploads:
        print(f" {len(failed_uploads)} uploads failed:")
        for failure in failed_uploads[:5]:  # Show first 5 failures
            print(f"   - Record {failure.get('record', 'Unknown')}: {failure['error']}")
        if len(failed_uploads) > 5:
            print(f"   - ... and {len(failed_uploads)-5} more failures")
    
    return success_count, failed_uploads

# Login Window
class LoginWindow:
    def __init__(self):
        self.authenticated_user = None
        self.login_window = tk.Tk()
        self.login_window.title("Microsoft Account Login")
        self.login_window.geometry("400x300")
        self.login_window.configure(bg="#f2f2f2")
        self.login_window.resizable(False, False)
        
        # Center the window
        self.login_window.transient()
        self.login_window.grab_set()
        
        # Center on screen
        self.login_window.update_idletasks()
        x = (self.login_window.winfo_screenwidth() // 2) - (400 // 2)
        y = (self.login_window.winfo_screenheight() // 2) - (300 // 2)
        self.login_window.geometry(f"400x300+{x}+{y}")
        
        self.setup_ui()
        
    def setup_ui(self):
        # Title
        title_label = tk.Label(self.login_window, text="VAT Reconciliation Tool", 
                              font=("Helvetica", 14, "bold"), bg="#f2f2f2")
        title_label.pack(pady=20)
        
        # Login section
        login_frame = tk.Frame(self.login_window, bg="#f2f2f2")
        login_frame.pack(pady=30)
        
        tk.Label(login_frame, text="Please login with your Microsoft account", 
                font=("Helvetica", 11), bg="#f2f2f2").pack(pady=10)
        
        self.login_btn = tk.Button(login_frame, text="Login with Microsoft", 
                                  command=self.authenticate, width=25, height=2,
                                  bg="#0078d4", fg="white", font=("Helvetica", 10, "bold"))
        self.login_btn.pack(pady=15)
        
        self.status_label = tk.Label(login_frame, text="", bg="#f2f2f2", font=("Helvetica", 9))
        self.status_label.pack(pady=5)
        
        # Exit button
        tk.Button(login_frame, text="Exit", command=self.exit_app, width=15,
                 bg="#f44336", fg="white").pack(pady=20)
        
    def authenticate(self):
        """Handle user authentication"""
        if timeout_handler:
            timeout_handler.reset_activity()
            
        def run_auth():
            try:
                user_info = authenticate_user()
                if user_info:
                    self.authenticated_user = user_info
                    self.login_window.after(0, self.show_success_and_continue)
                else:
                    self.login_window.after(0, lambda: self.show_auth_failed())
                    
            except Exception as e:
                self.login_window.after(0, lambda: self.show_auth_error(str(e)))
        
        # Show loading message
        self.status_label.config(text="Authenticating...", fg="blue")
        self.login_btn.config(state="disabled")
        self.login_window.update()
        
        # Run authentication in background thread to avoid blocking UI
        threading.Thread(target=run_auth, daemon=True).start()
    
    def show_success_and_continue(self):
        """Show success message and automatically continue"""
        self.status_label.config(text="✓ Success! Loading application...", fg="green")
        self.login_window.update()
        
        # Automatically close window after brief delay (300ms)
        self.login_window.after(300, self.login_window.destroy)
    
    def show_auth_failed(self):
        """Show authentication failed message"""
        self.status_label.config(text="✗ Authentication failed", fg="red")
        self.login_btn.config(state="normal")
    
    def show_auth_error(self, error_msg):
        """Show authentication error message"""
        self.status_label.config(text="✗ Authentication error", fg="red")
        self.login_btn.config(state="normal")
        messagebox.showerror("Login Error", f"Authentication error: {error_msg}")
        
    def exit_app(self):
        """Exit the application"""
        self.login_window.destroy()
        sys.exit(0)
    
    def show(self):
        """Show the login window and return user info"""
        self.login_window.mainloop()
        return self.authenticated_user

# GUI App
class VATUploaderApp:
    def __init__(self, root, authenticated_user):
        self.root = root
        self.root.title("Financial VAT Reconciliation Tool")
        self.root.geometry("520x480")
        self.root.configure(bg="#f2f2f2")

        # Initialize timeout handler
        global timeout_handler
        if timeout_handler is None:
            timeout_handler = AppTimeoutHandler(timeout_minutes=30, check_interval=60)
            timeout_handler.start_monitoring()
        
        # Bind all user interaction events to reset activity
        self.root.bind('<Button>', lambda e: timeout_handler.reset_activity())
        self.root.bind('<Key>', lambda e: timeout_handler.reset_activity())
        self.root.bind('<Motion>', lambda e: timeout_handler.reset_activity())

        self.file_path = ""
        self.processed_data = None
        self.trust_var = tk.StringVar()
        self.authenticated_user = authenticated_user
        
        # Clear all processed data attributes to ensure clean state
        self.overpaid_df = None
        self.underpaid_df = None
        self.output_file = None

        # Title with user info
        tk.Label(root, text="VAT Reconciliation Tool", bg="#f2f2f2", font=("Helvetica", 14, "bold")).pack(pady=10)
        
        # User info display
        user_frame = tk.Frame(root, bg="#e8f4fd", relief="solid", bd=1)
        user_frame.pack(pady=5, padx=20)
        
        tk.Label(user_frame, text=f"Logged in as: {authenticated_user['name']}", 
                bg="#e8f4fd", fg="green", font=("Helvetica", 9, "bold")).pack(pady=5)
        tk.Label(user_frame, text=f"Email: {authenticated_user['email']}", 
                bg="#e8f4fd", fg="gray", font=("Helvetica", 8)).pack(pady=(0,5))
        
        # Drag and drop File operations
        tk.Button(root, text="Select File", command=self.select_file, width=25, bg="#4CAF50", fg="white").pack(pady=5)
        #self.file_label = tk.Label(root, text="No file selected", bg="#f2f2f2")
        #self.file_label.pack(pady=2)

        # Making drag & drop area more visible
        self.file_label = tk.Label(root, text="No file selected\n(Drag and drop files here)", 
                                bg="#f0f8ff", relief="sunken", bd=2, 
                                height=4, width=45, font=("Arial", 9))
        self.file_label.pack(pady=5, padx=10, fill="none")

         # Enable drag & drop
        try:
            self.file_label.drop_target_register(tkdnd.DND_FILES)
            self.file_label.dnd_bind('<<Drop>>', self.drop_file)
            #print("Drag & drop enabled successfully")  # Debug message
        except Exception as e:
            print(f"Drag & drop setup failed: {e}")  # Show error for debugging
            # Make label more visible for drag & drop
            self.file_label.config(relief="sunken", bd=1)
                
        tk.Button(root, text="Delete Selected File", command=self.delete_selected_file, width=25, bg="#f44336", fg="white").pack(pady=5)
        tk.Button(root, text="Process & Preview Report", command=self.process_file, width=25, bg="#2196F3", fg="white").pack(pady=5)

        tk.Label(root, text="Select Client Trust:", bg="#f2f2f2").pack(pady=5)
        self.trust_dropdown = ttk.Combobox(root, textvariable=self.trust_var, values=[
            "BEH", "BIRM", "ELHT", "HERTS", "HULL", "LTH", "LAS", "MEH",
            "NCA", "NEL", "NLAG", "STEES", "UHD", "UHMB", "WHT"])
        self.trust_dropdown.pack(pady=5)

        tk.Button(root, text="Upload to Database", command=self.upload_to_dv, width=25, bg="#06b9b1", fg="white", font=("Helvetica", 10, "bold")).pack(pady=15)

        # Logo at the right corner 
        self.add_logo_to_top_left()

    def resource_path(self, relative_path):
        """Get absolute path to resource (works with PyInstaller)."""
        if hasattr(sys, '_MEIPASS'):
            return os.path.join(sys._MEIPASS, relative_path)
        return os.path.abspath(relative_path)
    
    # Add Elfs Logo to Top left
    def add_logo_to_top_left(self, image_filename="Elfs.png", size=(80, 80)):
        """Adds a resized logo to the top-right corner of the window."""
        try:
            logo_path = self.resource_path(image_filename)
            logo_image = Image.open(logo_path)
            logo_image = logo_image.resize(size, Image.LANCZOS)
            logo_img = ImageTk.PhotoImage(logo_image)

            logo_label = tk.Label(self.root, image=logo_img, bg=self.root["bg"], borderwidth=0)
            logo_label.image = logo_img  # Prevent garbage collection
            logo_label.place(relx=0.0, y=10, anchor="nw", x=10)

        except Exception as e:
            messagebox.showerror("Error", f"Failed to add logo:\n{e}")

    def select_file(self):
        if timeout_handler:
            timeout_handler.reset_activity()
        file_path = filedialog.askopenfilename(filetypes=[("Excel files", "*.xlsx"),
                                                          ("CSV files", "*.csv"),
                                                          ("OpenDocument Spreadsheet", "*.ods"),
                                                          ("All supported files", "*.xlsx *.csv *.ods" )
                                                          ])
        if file_path:
            self.file_path = file_path
            # Clear all processed data when selecting a new file
            self.clear_processed_data()
            self.file_label.config(text=f"Loaded: {os.path.basename(self.file_path)}")

    def drop_file(self, event):
        if timeout_handler:
            timeout_handler.reset_activity()
        
        try:
            # Get the dropped file path
            file_path = event.data.strip('{}')  # Remove braces if present
            
            # Validate it's a supported file type
            valid_extensions = ('.xlsx', '.csv', '.ods')
            if not file_path.lower().endswith(valid_extensions):
                messagebox.showerror("Error", "Please select a valid file (.xlsx, .csv, or .ods)")
                return
                
            # Set the file path and update UI (same as select_file does)
            self.file_path = file_path
            self.clear_processed_data()
            self.file_label.config(text=f"Loaded: {os.path.basename(self.file_path)}")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load dropped file: {e}")

    def clear_processed_data(self):
        """Clear all processed data to ensure clean state"""
        self.processed_data = None
        self.overpaid_df = None
        self.underpaid_df = None
        self.output_file = None

    def delete_selected_file(self):
        if timeout_handler:
            timeout_handler.reset_activity()
        if self.file_path:
            confirm = messagebox.askyesno("Confirm Removal", f"Remove {os.path.basename(self.file_path)} from memory?")
            if confirm:
                self.file_path = ""
                # Clear ALL processed data when deleting file
                self.clear_processed_data()
                self.file_label.config(text="No file selected")
                messagebox.showinfo("File Removed", "File and all processed data deleted successfully.")
        else:
            messagebox.showwarning("No File", "No file is currently loaded.")

    def process_file(self):
        if timeout_handler:
            timeout_handler.reset_activity()
        if not self.file_path:
            messagebox.showerror("Error", "Please select a file first.")
            return
        
        try:
            # Determine file type and engine
            file_extension = os.path.splitext(self.file_path)[1].lower()
            
            # Read file based on extension
            if file_extension == '.csv':
                # Handle CSV files
                try:
                    df = pd.read_csv(self.file_path, encoding='utf-8')
                except UnicodeDecodeError:
                    try:
                        df = pd.read_csv(self.file_path, encoding='latin-1')
                    except UnicodeDecodeError:
                        df = pd.read_csv(self.file_path, encoding='cp1252')
            
            elif file_extension in ['.xlsx', '.xlsm']:
                # Modern Excel files
                df = pd.read_excel(self.file_path, sheet_name=0, engine='openpyxl')
            
            elif file_extension == '.xls':
                # Legacy Excel files
                df = pd.read_excel(self.file_path, sheet_name=0, engine='xlrd')
            
            elif file_extension == '.ods':
                # OpenDocument Spreadsheet
                df = pd.read_excel(self.file_path, sheet_name=0, engine='odf')
            
            elif file_extension in ['.xlsb']:
                # Excel Binary files
                df = pd.read_excel(self.file_path, sheet_name=0, engine='pyxlsb')
            
            else:
                raise ValueError(f"Unsupported file type: {file_extension}")
            
            # Clean column names
            df.columns = df.columns.str.strip()
            
            # Verify required columns exist
            if 'Gross Amount' not in df.columns:
                available_cols = ', '.join(df.columns.tolist())
                raise ValueError(f"Required column 'Gross Amount' not found. Available columns: {available_cols}")
            
            # Process data/ Criteria for processing 
            self.overpaid_df = df[df['Gross Amount'] >= 1000].copy()
            self.underpaid_df = df[df['Gross Amount'] < 1000].copy()
            
            sheets = {
                'Actual': df,
                'Overpaid': self.overpaid_df,
                'Underpaid': self.underpaid_df
            }
            
            # Save dialog
            save_path = filedialog.asksaveasfilename(
                defaultextension=".xlsx",
                filetypes=[
                    ("Excel files (*.xlsx)", "*.xlsx"),
                    ("Excel 97-2003 (*.xls)", "*.xls"),
                    ("CSV files (*.csv)", "*.csv")
                ],
                title="Save Split Report As"
            )
            
            if not save_path:
                messagebox.showwarning("Cancelled", "Save operation cancelled.")
                return
            
            self.output_file = save_path
            output_extension = os.path.splitext(save_path)[1].lower()
            
            # Save based on selected format
            if output_extension == '.csv':
                # Save as CSV (only the main data)
                df.to_csv(self.output_file, index=False, encoding='utf-8')
            elif output_extension == '.xls':
                # Save as legacy Excel
                with pd.ExcelWriter(self.output_file, engine='xlwt') as writer:
                    for name, data in sheets.items():
                        # xlwt has sheet name length limitations
                        sheet_name = name[:31] if len(name) > 31 else name
                        data.to_excel(writer, sheet_name=sheet_name, index=False)
            else:
                # Save as modern Excel (.xlsx)
                with pd.ExcelWriter(self.output_file, engine='openpyxl') as writer:
                    for name, data in sheets.items():
                        data.to_excel(writer, sheet_name=name, index=False)
            
            # Try to open the file
            try:
                if os.name == 'nt':  # Windows
                    os.startfile(self.output_file)
                elif os.name == 'posix':  # macOS and Linux
                    if sys.platform == 'darwin':  # macOS
                        os.system(f'open "{self.output_file}"')
                    else:  # Linux
                        os.system(f'xdg-open "{self.output_file}"')
            except Exception as e:
                messagebox.showerror("Open Failed", f"File saved successfully but could not open automatically: {e}")
            
            messagebox.showinfo("Success", f"Report split and saved successfully.\nRows processed: {len(df)}\nOverpaid entries: {len(self.overpaid_df)}\nUnderpaid entries: {len(self.underpaid_df)}")
    
        except FileNotFoundError:
            messagebox.showerror("File Error", "Selected file not found. Please select a valid file.")
            self.clear_processed_data()
        
        except ValueError as e:
            messagebox.showerror("Data Error", str(e))
            self.clear_processed_data()
        
        except Exception as e:
            error_msg = f"Failed to process file: {str(e)}"
            if "No module named" in str(e):
                if "xlrd" in str(e):
                    error_msg += "\n\nTo process .xls files, install: pip install xlrd"
                elif "odf" in str(e):
                    error_msg += "\n\nTo process .ods files, install: pip install odfpy"
                elif "pyxlsb" in str(e):
                    error_msg += "\n\nTo process .xlsb files, install: pip install pyxlsb"
            
            messagebox.showerror("Processing Error", error_msg)
            self.clear_processed_data()
   
    def upload_to_dv(self):
        """Ultra-fast concurrent upload to Dataverse"""
        if timeout_handler:
            timeout_handler.reset_activity()
            
        # Check if processed data exists and is valid
        if (self.overpaid_df is None or self.underpaid_df is None or 
            (len(self.overpaid_df) == 0 and len(self.underpaid_df) == 0)):
            messagebox.showerror("Error", "Please select and process a file first.")
            return

        trust_name = self.trust_var.get()
        if not trust_name:
            messagebox.showerror("Error", "Please select a client trust.")
            return

        # Calculate totals for confirmation
        total_overpaid = len(self.overpaid_df)
        total_underpaid = len(self.underpaid_df)
        total_records = total_overpaid + total_underpaid

        confirm = messagebox.askyesno("DATABASE UPLOAD CONFIRMATION", 
                                    f"Trust: {trust_name}\n"
                                    f"Overpaid records: {total_overpaid:,}\n"
                                    f"Underpaid records: {total_underpaid:,}\n"
                                    f"Total records: {total_records:,}\n\n"
                                    f"Uploaded by: {self.authenticated_user['name']}\n\n"
                                    f"Smart Features:\n"
                                    f"• Rate limit protection (7500 req/5min)\n"
                                    f"• Batch processing (50 records/batch)\n"
                                    f"• Auto-retry on failures\n"
                                    f"• 8 concurrent threads\n\n"
                                    f"Estimated upload time: {total_records//100} - {total_records//50} seconds\n\n"
                                    f"Continue with upload?")
        if not confirm:
            return

        # SET UPLOADING STATUS TO PREVENT TIMEOUT
        if timeout_handler:
            timeout_handler.set_uploading_status(True)

        # Create enhanced progress window
        self.progress_win = tk.Toplevel(self.root)
        self.progress_win.title("UPLOADING TO DATABASE")
        self.progress_win.geometry("550x300")
        self.progress_win.resizable(False, False)
        self.progress_win.grab_set()
        self.progress_win.configure(bg="#f0f8ff")

        # Progress window styling
        title_frame = tk.Frame(self.progress_win, bg="#4CAF50")
        title_frame.pack(fill="x", pady=0)
        
        tk.Label(title_frame, text="Uploading.....", 
                font=("Helvetica", 12, "bold"), bg="#4CAF50", fg="white").pack(pady=8)

        info_frame = tk.Frame(self.progress_win, bg="#f0f8ff")
        info_frame.pack(pady=10)
        
        tk.Label(info_frame, text=f"User: {self.authenticated_user['name']}", 
                bg="#f0f8ff", font=("Helvetica", 9)).pack()
        tk.Label(info_frame, text=f"Trust: {trust_name}", 
                bg="#f0f8ff", font=("Helvetica", 9, "bold")).pack()
        tk.Label(info_frame, text=f"Total Records: {total_records:,}", 
                bg="#f0f8ff", font=("Helvetica", 9, "bold")).pack()

        # Progress bars
        progress_frame = tk.Frame(self.progress_win, bg="#f0f8ff")
        progress_frame.pack(pady=10)
        
        tk.Label(progress_frame, text="Overall Progress:", bg="#f0f8ff", font=("Helvetica", 9, "bold")).pack()
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate', maximum=total_records, length=400)
        self.progress_bar.pack(pady=5)
        
        self.progress_label = tk.Label(progress_frame, text="Starting upload...", bg="#f0f8ff", font=("Helvetica", 9))
        self.progress_label.pack(pady=2)
        
        self.speed_label = tk.Label(progress_frame, text="Speed: Calculating...", bg="#f0f8ff", font=("Helvetica", 8), fg="blue")
        self.speed_label.pack()

        # Upload tracking
        self.upload_start_time = time.time()
        self.completed_records = 0

        def update_progress(current, total, upload_type=""):
            """Enhanced progress update with speed calculation"""
            self.completed_records += current - (self.completed_records % total) if total > 0 else current
            
            # Calculate speed
            elapsed_time = time.time() - self.upload_start_time
            if elapsed_time > 0:
                speed = self.completed_records / elapsed_time
                self.speed_label.config(text=f"Speed: {speed:.1f} records/sec | Elapsed: {elapsed_time:.1f}s")
            
            # Update progress bar
            self.progress_bar['value'] = self.completed_records
            percent = (self.completed_records / total_records) * 100 if total_records > 0 else 0
            self.progress_label.config(text=f"Progress: {self.completed_records:,}/{total_records:,} ({percent:.1f}%) - {upload_type}")
            self.progress_win.update_idletasks()

        def run_smart_upload():
            """Execute the smart rate-limited upload"""
            try:
                print(f"UPLOAD STARTING - Total: {total_records:,} records")
                user_email = self.authenticated_user['email']
                
                # Track progress across both uploads
                overpaid_completed = 0
                
                # Upload overpaid records concurrently
                if total_overpaid > 0:
                    print(f"Starting concurrent upload of {total_overpaid:,} overpaid records...")
                    
                    def overpaid_progress(current, total):
                        update_progress(current, total_records, f"Uploading Overpaid ({current}/{total})")
                    
                    overpaid_success, overpaid_failures = upload_to_dataverse_smart(
                        self.overpaid_df, "Overpaid", trust_name, TABLE_NAME, user_email,
                        overpaid_progress, max_workers=8, batch_size=50
                    )
                    overpaid_completed = overpaid_success
                    print(f"Overpaid upload completed: {overpaid_success}/{total_overpaid}")

                # Upload underpaid records concurrently  
                if total_underpaid > 0:
                    print(f"Starting concurrent upload of {total_underpaid:,} underpaid records...")
                    
                    def underpaid_progress(current, total):
                        update_progress(overpaid_completed + current, total_records, f"Uploading Underpaid ({current}/{total})")
                    
                    underpaid_success, underpaid_failures = upload_to_dataverse_smart(
                        self.underpaid_df, "Underpaid", trust_name, TABLE_NAME, user_email,
                        underpaid_progress, max_workers=8, batch_size=50
                    )
                    print(f"Underpaid upload completed: {underpaid_success}/{total_underpaid}")

                # Calculate final results
                total_success = (overpaid_success if total_overpaid > 0 else 0) + (underpaid_success if total_underpaid > 0 else 0)
                total_failures = (len(overpaid_failures) if total_overpaid > 0 else 0) + (len(underpaid_failures) if total_underpaid > 0 else 0)
                total_time = time.time() - self.upload_start_time
                avg_speed = total_success / total_time if total_time > 0 else 0

                # Close progress window
                self.progress_win.destroy()

                # Show comprehensive results
                success_msg = (
                    f"RESULTS SUMMARY:\n"
                    f"Successfully uploaded: {total_success:,}/{total_records:,} records\n"
                    f"Failed uploads: {total_failures:,}\n"
                    f"Total time: {total_time:.1f} seconds\n"
                    f"Average speed: {avg_speed:.1f} records/second\n\n"
                    f"Trust: {trust_name}\n"
                    f"Uploaded by: {self.authenticated_user['name']}\n\n"
                )

                if total_failures == 0:
                    success_msg += "ALL PROCESSED RECORDS UPLOADED SUCCESSFULLY!"
                    messagebox.showinfo("Upload Success!", success_msg)
                else:
                    success_msg += f" {total_failures} records failed - check console for details"
                    messagebox.showwarning("Upload Completed with Issues", success_msg)

                print(f"SMART UPLOAD FINISHED: {total_success}/{total_records} in {total_time:.1f}s ({avg_speed:.1f}/sec)")

            except Exception as e:
                print(f"UPLOAD FAILED: {e}")
                print(f"Traceback: {traceback.format_exc()}")
                self.progress_win.destroy()
                messagebox.showerror("Upload Failed", f"Smart upload failed:\n{str(e)}")
            finally:
                if timeout_handler:
                    timeout_handler.set_uploading_status(False)

        # Start the smart upload in background thread
        threading.Thread(target=run_smart_upload, daemon=True).start()


if __name__ == "__main__":
    try:
        # Show login window first
        login_window = LoginWindow()
        authenticated_user = login_window.show()
    
        # If user authenticated successfully, show main app
        if authenticated_user:
            root = tkdnd.TkinterDnD.Tk()
            app = VATUploaderApp(root, authenticated_user)
            root.mainloop()
        else:
            # User closed login window or failed to authenticate
            sys.exit(0)
    finally:
        # Cleanup timeout handler on exit
        if timeout_handler:
            timeout_handler.stop()