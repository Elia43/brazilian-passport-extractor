import base64
import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageTk, ImageEnhance, ImageFilter
import threading
import re
import configparser
from datetime import datetime

# ======================================================================
# BACKEND DEVELOPER: CHOOSE YOUR API HERE BY UNCOMMENTING ONLY ONE LINE
# ======================================================================
USE_OPENAI = True  # Set to True to use OpenAI, False to use Anthropic
# API Keys – read from environment variables for safety
from dotenv import load_dotenv
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = "claude-3-5-sonnet-20241022"  # Claude model to use

# Initialize API clients based on selection
if USE_OPENAI:
    try:
        # For newer versions of OpenAI
        from openai import OpenAI
        USING_OPENAI_NEW_API = True
    except ImportError:
        try:
            # For older versions of OpenAI
            import openai
            USING_OPENAI_NEW_API = False
        except ImportError:
            messagebox.showerror("Error", "OpenAI library not installed. Please install it using: pip install openai")
            raise
else:
    try:
        # Import Anthropic library
        import anthropic
    except ImportError:
        messagebox.showerror("Error", "Anthropic library not installed. Please install it using: pip install anthropic")
        raise

class PassportDetector:
    def __init__(self, root):
        self.root = root
        self.root.title("Brazilian Passport Detector")
        self.root.geometry("900x700")
        
        # Initialize variables
        self.passport_image_path = None
        self.back_image_path = None
        self.results_data = None
        
        # Set API clients based on selection
        if USE_OPENAI:
            if USING_OPENAI_NEW_API:
                self.client = OpenAI(api_key=OPENAI_API_KEY)
            else:
                openai.api_key = OPENAI_API_KEY
        else:
            self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        
        # Display which API is being used
        api_name = "OpenAI" if USE_OPENAI else "Claude (Anthropic)"
        self.api_label_text = f"Using API: {api_name}"
        
        # Set up the UI
        self.setup_ui()
    
    def setup_ui(self):
        # Main frame with notebook tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Tab for image upload and processing
        self.upload_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.upload_tab, text="Upload & Process")
        
        # Tab for results display
        self.results_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.results_tab, text="Results")
        
        # Tab for raw JSON data (hidden from regular users but accessible for debugging)
        self.raw_data_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.raw_data_tab, text="Raw Data")
        
        # Set up upload tab
        self.setup_upload_tab()
        
        # Set up results tab
        self.setup_results_tab()
        
        # Set up raw data tab
        self.setup_raw_data_tab()
    
    def setup_upload_tab(self):
        # Main frame
        main_frame = ttk.Frame(self.upload_tab, padding=10)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # API indicator label
        api_label = ttk.Label(main_frame, text=self.api_label_text, 
                            font=("Arial", 10, "italic"))
        api_label.pack(anchor=tk.NE, pady=(0, 5))
        
        # Header with instructions
        header_label = ttk.Label(main_frame, text="Upload Brazilian Passport Images", 
                                font=("Arial", 14, "bold"))
        header_label.pack(pady=(0, 15))
        
        instructions_label = ttk.Label(main_frame, 
                                      text="Upload clear images of your Brazilian passport pages for best results.\nYou can upload the main page and any additional pages if needed.",
                                      font=("Arial", 10),
                                      justify=tk.CENTER)
        instructions_label.pack(pady=(0, 15))
        
        # Image selection frame
        image_frame = ttk.Frame(main_frame)
        image_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # Main passport page frame
        passport_frame = ttk.LabelFrame(image_frame, text="Main Passport Page")
        passport_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)
        
        self.passport_image_label = ttk.Label(passport_frame, text="No image selected", background="lightgray")
        self.passport_image_label.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)
        
        passport_btn = ttk.Button(passport_frame, text="Select Main Page", command=self.select_passport_image)
        passport_btn.pack(pady=10)
        
        # Additional page frame (optional)
        additional_frame = ttk.LabelFrame(image_frame, text="Additional Page (Optional)")
        additional_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=5)
        
        self.back_image_label = ttk.Label(additional_frame, text="No image selected", background="lightgray")
        self.back_image_label.pack(fill=tk.BOTH, expand=True, pady=5, padx=5)
        
        back_btn = ttk.Button(additional_frame, text="Select Additional Page", command=self.select_back_image)
        back_btn.pack(pady=10)
        
        # Process button frame
        process_frame = ttk.Frame(main_frame)
        process_frame.pack(fill=tk.X, pady=20)
        
        self.progress = ttk.Progressbar(process_frame, orient=tk.HORIZONTAL, length=100, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=5)
        
        # Status label
        self.status_var = tk.StringVar(value="Ready to process")
        status_label = ttk.Label(process_frame, textvariable=self.status_var)
        status_label.pack(pady=5)
        
        # Create a custom style for the process button
        style = ttk.Style()
        style.configure("Accent.TButton", font=("Arial", 11, "bold"))
        
        process_btn = ttk.Button(process_frame, text="Extract Passport Information", 
                               command=self.start_processing_thread, style="Accent.TButton")
        process_btn.pack(fill=tk.X, pady=5)
    
    def setup_results_tab(self):
        # Main frame for results
        results_frame = ttk.Frame(self.results_tab, padding=10)
        results_frame.pack(fill=tk.BOTH, expand=True)
        
        # Results header
        results_header = ttk.Label(results_frame, text="Extracted Passport Information", 
                                 font=("Arial", 14, "bold"))
        results_header.pack(pady=(0, 15))
        
        # Passport info display
        self.passport_info = ttk.Treeview(results_frame, columns=("field", "value"), show="headings")
        self.passport_info.heading("field", text="Field")
        self.passport_info.heading("value", text="Value")
        self.passport_info.column("field", width=200)
        self.passport_info.column("value", width=400)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.passport_info.yview)
        self.passport_info.configure(yscrollcommand=scrollbar.set)
        
        # Pack widgets
        self.passport_info.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Add button frame
        button_frame = ttk.Frame(self.results_tab)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Add save button
        save_btn = ttk.Button(button_frame, text="Save Results as JSON", command=self.save_results_as_json)
        save_btn.pack(side=tk.RIGHT, padx=5)
        
        # Add copy button
        copy_btn = ttk.Button(button_frame, text="Copy to Clipboard", 
                             command=self.copy_results_to_clipboard)
        copy_btn.pack(side=tk.RIGHT, padx=5)
    
    def setup_raw_data_tab(self):
        # Create frame for raw data
        frame = ttk.Frame(self.raw_data_tab, padding=10)
        frame.pack(fill=tk.BOTH, expand=True)
        
        # Create Text widget for raw JSON
        self.raw_text = tk.Text(frame, wrap=tk.WORD, font=("Consolas", 10))
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=self.raw_text.yview)
        self.raw_text.configure(yscrollcommand=scrollbar.set)
        
        self.raw_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Add button frame
        button_frame = ttk.Frame(self.raw_data_tab)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Add copy button
        copy_btn = ttk.Button(
            button_frame, 
            text="Copy to Clipboard", 
            command=lambda: self.root.clipboard_append(self.raw_text.get(1.0, tk.END))
        )
        copy_btn.pack(side=tk.RIGHT, padx=5)
        
        # Add save button
        save_btn = ttk.Button(
            button_frame,
            text="Save Raw Data",
            command=self.save_raw_data
        )
        save_btn.pack(side=tk.RIGHT, padx=5)
    
    def select_passport_image(self):
        """Handler for selecting main passport page"""
        file_path = filedialog.askopenfilename(
            title="Select Main Passport Page",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")]
        )
        if file_path:
            self.passport_image_path = file_path
            self.display_image(file_path, self.passport_image_label)
    
    def select_back_image(self):
        """Handler for selecting additional page"""
        file_path = filedialog.askopenfilename(
            title="Select Additional Page",
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")]
        )
        if file_path:
            self.back_image_path = file_path
            self.display_image(file_path, self.back_image_label)
    
    def display_image(self, image_path, label):
        """Display an image in the given label"""
        try:
            img = Image.open(image_path)
            # Calculate aspect ratio
            width, height = img.size
            aspect_ratio = width / height
            new_width = 350
            new_height = int(new_width / aspect_ratio)
            
            # Resize with aspect ratio preserved
            img = img.resize((new_width, new_height), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            
            label.config(image=photo)
            label.image = photo  # Keep a reference to prevent garbage collection
        except Exception as e:
            messagebox.showerror("Image Error", f"Failed to display image: {str(e)}")
    
    def enhance_image(self, image_path):
        """Enhance image for better text recognition - always applied automatically"""
        try:
            img = Image.open(image_path)
            
            # Convert to RGB if not already
            if img.mode != 'RGB':
                img = img.convert('RGB')
            
            # Apply a series of enhancements for better text extraction
            # Increase contrast
            enhancer = ImageEnhance.Contrast(img)
            img = enhancer.enhance(1.7)
            
            # Increase sharpness
            enhancer = ImageEnhance.Sharpness(img)
            img = enhancer.enhance(2.0)
            
            # Apply subtle unsharp mask
            try:
                img = img.filter(ImageFilter.UnsharpMask(radius=2.0, percent=170, threshold=3))
            except AttributeError:
                pass  # Skip if UnsharpMask is not available
            
            # Save enhanced image with unique timestamp to avoid conflicts
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            filename = os.path.basename(image_path)
            base, ext = os.path.splitext(filename)
            temp_dir = os.path.dirname(image_path) or "."
            temp_path = os.path.join(temp_dir, f"{base}enhanced{timestamp}{ext}")
            
            img.save(temp_path)
            return temp_path
        except Exception as e:
            messagebox.showerror("Enhancement Error", f"Failed to enhance image: {str(e)}")
            return image_path  # Return original path if enhancement fails
    
    def encode_image(self, image_path):
        """Encode image to base64 for API submission"""
        try:
            with open(image_path, "rb") as image_file:
                return base64.b64encode(image_file.read()).decode('utf-8')
        except Exception as e:
            raise Exception(f"Failed to encode image: {str(e)}")
    
    def start_processing_thread(self):
        """Start processing in a separate thread to keep UI responsive"""
        # Validate inputs
        if not self.passport_image_path:
            messagebox.showerror("Error", "Please select at least the main passport page.")
            return
        
        # Check API setup
        if USE_OPENAI and not OPENAI_API_KEY:
            messagebox.showerror("Error", "OpenAI API key not set.")
            return
        elif not USE_OPENAI and not ANTHROPIC_API_KEY:
            messagebox.showerror("Error", "Anthropic API key not set.")
            return
        
        # Start progress indicator
        self.progress.start()
        self.status_var.set("Processing images... Please wait.")
        
        # Start processing thread
        processing_thread = threading.Thread(target=self.process_images)
        processing_thread.daemon = True
        processing_thread.start()
    
    def process_images(self):
        """Process the passport images using selected API"""
        enhanced_passport = None
        enhanced_back = None
        
        try:
            # Always enhance images for better results
            self.update_status("Enhancing images for better text recognition...")
            enhanced_passport = self.enhance_image(self.passport_image_path)
            
            if self.back_image_path:
                enhanced_back = self.enhance_image(self.back_image_path)
            
            # Extract data from images with automatic retry
            self.update_status(f"Analyzing passport images using {'OpenAI' if USE_OPENAI else 'Claude'}...")
            
            # Set retry count
            retry_attempts = 2  # Default to 2 retries
            result_data = None
            last_error = None
            
            # Process with retries
            for attempt in range(retry_attempts + 1):
                if attempt > 0:
                    self.update_status(f"Retry attempt {attempt}/{retry_attempts}...")
                
                try:
                    # Extract information using the selected API
                    if USE_OPENAI:
                        # Use OpenAI models
                        model_to_try = "gpt-4o" if attempt == 0 else "gpt-4-vision-preview"
                        self.update_status(f"Using OpenAI model: {model_to_try}")
                        
                        result_data = self.extract_with_openai(
                            enhanced_passport, 
                            enhanced_back,
                            model=model_to_try
                        )
                    else:
                        # Use Claude
                        self.update_status(f"Using Claude model: {CLAUDE_MODEL}")
                        result_data = self.extract_with_claude(
                            enhanced_passport,
                            enhanced_back
                        )
                    
                    # Check if we got reasonable data
                    if result_data and (
                        'passport_number' in result_data 
                        and result_data['passport_number'] 
                        and not any(key.startswith('error') for key in result_data)
                    ):
                        break  # Successful extraction, exit retry loop
                    
                    # If data seems incomplete, continue retrying
                    self.update_status(f"Data may be incomplete. Retrying... ({attempt + 1}/{retry_attempts + 1})")
                    
                except Exception as e:
                    last_error = e
                    self.update_status(f"Error in attempt {attempt + 1}: {str(e)}. Retrying...")
                    # Wait a moment before retry
                    import time
                    time.sleep(1)
            
            # If all retries failed, raise the last error
            if not result_data and last_error:
                raise last_error
            
            # Clean up enhanced images
            if enhanced_passport and os.path.exists(enhanced_passport):
                os.remove(enhanced_passport)
                
            if enhanced_back and os.path.exists(enhanced_back):
                os.remove(enhanced_back)
            
            # Display results
            self.update_status("Processing complete!")
            self.root.after(0, lambda: self.display_results(result_data))
            self.root.after(0, lambda: self.notebook.select(1))  # Switch to results tab
            
        except Exception as e:
            error_msg = f"An error occurred: {str(e)}"
            self.update_status(f"Error: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("Processing Error", error_msg))
            
            # Clean up enhanced images in case of error
            for path in [enhanced_passport, enhanced_back]:
                if path and os.path.exists(path):
                    try:
                        os.remove(path)
                    except:
                        pass
                        
        finally:
            # Stop progress indicator
            self.root.after(0, self.progress.stop)
    
    def update_status(self, message):
        """Update status message safely from a background thread"""
        self.root.after(0, lambda: self.status_var.set(message))
    
    def extract_with_openai(self, passport_img_path, back_img_path=None, model="gpt-4o"):
        """Extract information using OpenAI's vision models"""
        # Encode main passport image to base64
        passport_img_b64 = self.encode_image(passport_img_path)
        
        # Create a specific prompt for passport information (Brazil)
        prompt = """
I need you to extract information from this Brazilian passport image.

Return ONLY a JSON object with these exact keys:
- passport_number
- surname
- given_names
- nationality
- place_of_birth
- date_of_birth
- sex
- date_of_issue
- date_of_expiry
- issuing_authority

Notes:
- Extract values exactly as printed on the document (do not translate names or places).
- Passport numbers are alphanumeric; do not assume a specific prefix.
- If a field is not visible or unreadable, return an empty string for that field.
"""
        
        # Create message with system role, user instructions, and images
        content = [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{passport_img_b64}"}}
        ]
        
        # Add second image if available
        if back_img_path:
            back_img_b64 = self.encode_image(back_img_path)
            content.append({"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{back_img_b64}"}})
        
        messages = [
            {
                "role": "system", 
                "content": "You are an expert at reading Portuguese and English text from Brazilian passports. Extract ALL visible fields and return ONLY a valid JSON object with exactly the specified keys, no extra text."
            },
            {
                "role": "user",
                "content": content
            }
        ]
        
        try:
            # Call the OpenAI API using the appropriate API format
            if USING_OPENAI_NEW_API:
                # New API format
                response = self.client.chat.completions.create(
                    model=model,
                    messages=messages,
                    max_tokens=4000,
                    temperature=0.0
                )
                raw_response = response.choices[0].message.content
            else:
                # Legacy API format
                response = openai.ChatCompletion.create(
                    model=model,
                    messages=messages,
                    max_tokens=4000,
                    temperature=0.0
                )
                raw_response = response.choices[0].message['content']
            
            # Update raw text tab with response
            self.root.after(0, lambda: self.update_raw_text(raw_response))
            
            # Parse and return JSON
            return self.parse_json_response(raw_response)
            
        except Exception as e:
            raise Exception(f"OpenAI API failed: {str(e)}")
    
    def extract_with_claude(self, passport_img_path, back_img_path=None):
        """Extract information using Claude's vision capabilities"""
        # Encode main passport image to base64
        passport_img_b64 = self.encode_image(passport_img_path)
        
        # Create a specific prompt for passport information (Brazil)
        prompt = """
I need you to extract information from this Brazilian passport image.

Return ONLY a JSON object with these exact keys:
- passport_number
- surname
- given_names
- nationality
- place_of_birth
- date_of_birth
- sex
- date_of_issue
- date_of_expiry
- issuing_authority

Notes:
- Extract values exactly as printed on the document (do not translate names or places).
- Passport numbers are alphanumeric; do not assume a specific prefix.
- If a field is not visible or unreadable, return an empty string for that field.
"""
        
        # Format for Anthropic's API
        content = [
            {"type": "text", "text": "You are an expert at reading Portuguese and English text from Brazilian passports. I'll show you passport page(s)."},
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": passport_img_b64}}
        ]
        
        # Add second image if available
        if back_img_path:
            back_img_b64 = self.encode_image(back_img_path)
            content.append({"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": back_img_b64}})
        
        content.append({"type": "text", "text": prompt})
        
        messages = [
            {
                "role": "user",
                "content": content
            }
        ]
        
        try:
            # Call the Anthropic API
            response = self.client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=4000,
                temperature=0.0,
                messages=messages
            )
            
            raw_response = response.content[0].text
            
            # Update raw text tab with response
            self.root.after(0, lambda: self.update_raw_text(raw_response))
            
            # Parse and return JSON
            return self.parse_json_response(raw_response)
            
        except Exception as e:
            raise Exception(f"Claude API failed: {str(e)}")
    
    def parse_json_response(self, response_text):
        """Parse JSON from API response text"""
        try:
            # Find JSON in the response text (handle cases where there might be extra text)
            json_match = re.search(r'({[\s\S]*})', response_text)
            if json_match:
                json_str = json_match.group(1)
                # Parse the JSON
                data = json.loads(json_str)
                return data
            else:
                # If no JSON found, try to parse the entire response
                return json.loads(response_text)
        except json.JSONDecodeError as e:
            print(f"JSON parsing error: {str(e)}")
            # Return empty dict if parsing fails
            return {}
    
    def update_raw_text(self, text):
        """Update the raw text display with API response"""
        self.raw_text.delete(1.0, tk.END)
        self.raw_text.insert(tk.END, text)
    
    def display_results(self, data):
        """Display the extracted information in the results tab"""
        # Save the data for later use
        self.results_data = data or {}
        
        # Clear existing data
        for row in self.passport_info.get_children():
            self.passport_info.delete(row)
        
        # Define field display order and labels (Brazil)
        fields = [
            ("passport_number", "Passport Number"),
            ("surname", "Surname"),
            ("given_names", "Given Names"),
            ("nationality", "Nationality"),
            ("place_of_birth", "Place of Birth"),
            ("date_of_birth", "Date of Birth"),
            ("sex", "Sex"),
            ("date_of_issue", "Date of Issue"),
            ("date_of_expiry", "Date of Expiry"),
            ("issuing_authority", "Issuing Authority"),
        ]
        
        # Add data to treeview
        for field, label in fields:
            value = self.results_data.get(field, "") or ""
            self.passport_info.insert("", tk.END, values=(label, value))
        
        # Update raw data tab with pretty-printed JSON
        try:
            pretty_json = json.dumps(self.results_data, indent=2, ensure_ascii=False)
            self.raw_text.delete(1.0, tk.END)
            self.raw_text.insert(tk.END, pretty_json)
        except:
            pass
    
    def save_results_as_json(self):
        """Save the extracted data as a JSON file"""
        if not self.results_data:
            messagebox.showinfo("No Data", "No data to save.")
            return
            
        # Ask user for file location
        file_path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", ".json"), ("All files", ".*")],
            title="Save Results As"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(self.results_data, f, indent=2, ensure_ascii=False)
                messagebox.showinfo("Success", f"Results saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save results: {str(e)}")
    
    def save_raw_data(self):
        """Save the raw text data to a file"""
        raw_data = self.raw_text.get(1.0, tk.END)
        if not raw_data.strip():
            messagebox.showinfo("No Data", "No raw data to save.")
            return
            
        # Ask user for file location
        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", ".txt"), ("All files", ".*")],
            title="Save Raw Data As"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(raw_data)
                messagebox.showinfo("Success", f"Raw data saved to {file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save raw data: {str(e)}")
    
    def copy_results_to_clipboard(self):
        """Copy results to clipboard in an easy-to-read format"""
        if not self.results_data:
            messagebox.showinfo("No Data", "No data to copy.")
            return
            
        # Create a formatted string with all data
        formatted_data = []
        for item in self.passport_info.get_children():
            values = self.passport_info.item(item)["values"]
            if values and len(values) == 2:
                formatted_data.append(f"{values[0]}: {values[1]}")
        
        clipboard_text = "\n".join(formatted_data)
        self.root.clipboard_clear()
        self.root.clipboard_append(clipboard_text)
        messagebox.showinfo("Copied", "Results copied to clipboard.")


def main():
    """Main function to run the application"""
    # Check for required libraries
    missing_libs = []
    try:
        import tkinter
    except ImportError:
        missing_libs.append("tkinter")
    
    try:
        from PIL import Image
    except ImportError:
        missing_libs.append("pillow")
    
    if USE_OPENAI:
        try:
            import openai
        except ImportError:
            missing_libs.append("openai")
    else:
        try:
            import anthropic
        except ImportError:
            missing_libs.append("anthropic")
    
    if missing_libs:
        print("Missing required libraries: " + ", ".join(missing_libs))
        print("Please install them using: pip install " + " ".join(missing_libs))
        input("Press Enter to exit...")
        return
    
    # Set up the application
    root = tk.Tk()
    app = PassportDetector(root)
    
    # Center the window on screen
    window_width = 900
    window_height = 700
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    
    x_coordinate = int((screen_width/2) - (window_width/2))
    y_coordinate = int((screen_height/2) - (window_height/2))
    
    root.geometry(f"{window_width}x{window_height}+{x_coordinate}+{y_coordinate}")
    
    # Run the application
    root.mainloop()

if __name__ == "__main__":
    main()
