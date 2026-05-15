import requests
import os

url = 'http://127.0.0.1:8000/api/orders/upload/'

test_file_path = 'test_upload.txt'
with open(test_file_path, 'w') as f:
    f.write('This is a test file for upload')

try:
    with open(test_file_path, 'rb') as f:
        files = {'file': ('test_upload.txt', f, 'text/plain')}
        response = requests.post(url, files=files)
        
        print(f'Status Code: {response.status_code}')
        print(f'Response: {response.json()}')
        
        if response.status_code == 200:
            data = response.json()
            if data.get('ok'):
                print(f'✅ Upload successful! URL: {data.get("url")}')
            else:
                print(f'❌ Upload failed: {data.get("error")}')
        else:
            print(f'❌ Server error: {response.text}')
            
except Exception as e:
    print(f'❌ Error: {e}')
finally:
    if os.path.exists(test_file_path):
        os.remove(test_file_path)