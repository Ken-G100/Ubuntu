import requests
import os
import hashlib
from urllib.parse import urlparse
from pathlib import Path
import mimetypes

class UbuntuImageFetcher:
    def __init__(self):
        self.download_dir = Path("Fetched_Images")
        self.seen_hashes = set()
        self.create_directories()
        
    def create_directories(self):
        """Create necessary directories respecting system structure"""
        self.download_dir.mkdir(exist_ok=True)
        
    def validate_url(self, url):
        """Validate URL format and safety"""
        parsed = urlparse(url)
        if not parsed.scheme in ['http', 'https']:
            raise ValueError("URL must use HTTP or HTTPS protocol")
        if not parsed.netloc:
            raise ValueError("Invalid URL format")
        return parsed
        
    def get_safe_filename(self, url, content_type):
        """Generate a safe filename based on URL and content type"""
        parsed = urlparse(url)
        original_name = Path(parsed.path).name
        
        if original_name and '.' in original_name:
            # Keep original extension if it exists
            return original_name
        
        # Generate filename based on content type
        extension = mimetypes.guess_extension(content_type) or '.bin'
        filename_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        return f"image_{filename_hash}{extension}"
    
    def is_safe_content_type(self, response):
        """Check if content type is safe for download"""
        safe_image_types = [
            'image/jpeg', 'image/jpg', 'image/png', 'image/gif',
            'image/webp', 'image/bmp', 'image/svg+xml'
        ]
        
        content_type = response.headers.get('content-type', '').lower()
        
        if not content_type.startswith('image/'):
            return False, f"Unsupported content type: {content_type}"
            
        if content_type not in safe_image_types:
            return False, f"Potentially unsafe image type: {content_type}"
            
        return True, content_type
    
    def check_response_headers(self, response):
        """Validate important HTTP headers before downloading"""
        headers_to_check = {
            'content-type': 'Missing content-type header',
            'content-length': 'Missing content-length header'
        }
        
        warnings = []
        for header, warning in headers_to_check.items():
            if header not in response.headers:
                warnings.append(warning)
        
        # Check content length
        try:
            content_length = int(response.headers.get('content-length', 0))
            if content_length > 50 * 1024 * 1024:  # 50MB limit
                warnings.append("File size exceeds 50MB limit")
        except ValueError:
            warnings.append("Invalid content-length header")
        
        return warnings
    
    def calculate_file_hash(self, content):
        """Calculate MD5 hash of file content for duplicate detection"""
        return hashlib.md5(content).hexdigest()
    
    def is_duplicate_image(self, content):
        """Check if image content is a duplicate"""
        file_hash = self.calculate_file_hash(content)
        if file_hash in self.seen_hashes:
            return True, file_hash
        self.seen_hashes.add(file_hash)
        return False, file_hash
    
    def fetch_single_image(self, url):
        """Fetch a single image with all safety checks"""
        try:
            print(f"\n🔍 Processing: {url}")
            
            # Validate URL
            parsed_url = self.validate_url(url)
            
            # Set safe headers for the request
            headers = {
                'User-Agent': 'UbuntuImageFetcher/1.0 (Community Respect Tool)',
                'Accept': 'image/jpeg,image/png,image/gif,image/webp,*/*'
            }
            
            # Make request with timeout and size limits
            response = requests.get(
                url, 
                headers=headers,
                timeout=15,
                stream=True  # Stream to handle large files safely
            )
            response.raise_for_status()
            
            # Check response headers
            header_warnings = self.check_response_headers(response)
            if header_warnings:
                print("   ⚠ Header warnings:", ", ".join(header_warnings))
            
            # Validate content type
            is_safe, content_type = self.is_safe_content_type(response)
            if not is_safe:
                raise ValueError(content_type)
            
            # Read content with size limit
            content = b""
            for chunk in response.iter_content(chunk_size=8192):
                content += chunk
                if len(content) > 50 * 1024 * 1024:  # 50MB limit
                    raise ValueError("File too large")
            
            # Check for duplicates
            is_dup, file_hash = self.is_duplicate_image(content)
            if is_dup:
                print(f"   ⚡ Duplicate detected (hash: {file_hash[:8]}...) - Skipping")
                return False, "Duplicate image"
            
            # Generate safe filename
            filename = self.get_safe_filename(url, content_type)
            filepath = self.download_dir / filename
            
            # Save file
            with open(filepath, 'wb') as f:
                f.write(content)
            
            print(f"   ✅ Successfully fetched: {filename}")
            print(f"   📁 Saved to: {filepath}")
            print(f"   🔒 File hash: {file_hash[:16]}...")
            
            return True, filepath
            
        except requests.exceptions.RequestException as e:
            error_msg = f"Network error: {e}"
            print(f"   ❌ {error_msg}")
            return False, error_msg
        except Exception as e:
            error_msg = f"Error: {e}"
            print(f"   ❌ {error_msg}")
            return False, error_msg
    
    def fetch_multiple_images(self, urls):
        """Fetch multiple images with progress tracking"""
        print(f"\n🌐 Processing {len(urls)} URL(s)")
        print("=" * 50)
        
        successful_downloads = 0
        failed_downloads = 0
        
        for i, url in enumerate(urls, 1):
            print(f"\n📦 Item {i}/{len(urls)}")
            success, result = self.fetch_single_image(url.strip())
            
            if success:
                successful_downloads += 1
            else:
                failed_downloads += 1
        
        return successful_downloads, failed_downloads

def main():
    print("""
    ┌─────────────────────────────────────────────┐
    │     Ubuntu Image Fetcher                    │
    │  A tool for mindful web connections         │
    └─────────────────────────────────────────────┘
    
    "A person is a person through other persons."
                    - Ubuntu Philosophy
    """)
    
    fetcher = UbuntuImageFetcher()
    
    while True:
        print("\nChoose an option:")
        print("1. Fetch single image")
        print("2. Fetch multiple images")
        print("3. Show download statistics")
        print("4. Exit")
        
        choice = input("\nEnter your choice (1-4): ").strip()
        
        if choice == '1':
            url = input("Enter image URL: ").strip()
            if url:
                success, result = fetcher.fetch_single_image(url)
                if success:
                    print(f"\n🎉 Download successful! Connection strengthened.")
                else:
                    print(f"\n💭 Learning from this experience. Community grows through shared challenges.")
        
        elif choice == '2':
            print("Enter URLs (one per line). Press Enter twice when done:")
            urls = []
            while True:
                url = input().strip()
                if not url:
                    break
                urls.append(url)
            
            if urls:
                successful, failed = fetcher.fetch_multiple_images(urls)
                print(f"\n📊 Summary:")
                print(f"   ✅ Successful: {successful}")
                print(f"   ❌ Failed: {failed}")
                print(f"\n🤝 Each connection enriches our collective experience.")
        
        elif choice == '3':
            print(f"\n📈 Download Statistics:")
            print(f"   Unique images fetched: {len(fetcher.seen_hashes)}")
            print(f"   Storage location: {fetcher.download_dir.absolute()}")
        
        elif choice == '4':
            print("\n🙏 Thank you for using Ubuntu Image Fetcher")
            print("Community is built one connection at a time.")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()