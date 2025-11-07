import json
import aiohttp
import requests

from task.clients.base import BaseClient
from task.constants import DIAL_ENDPOINT
from task.models.message import Message
from task.models.role import Role


class CustomDialClient(BaseClient):
    _endpoint: str

    def __init__(self, deployment_name: str):
        super().__init__(deployment_name)
        self._endpoint = DIAL_ENDPOINT + f"/openai/deployments/{deployment_name}/chat/completions"

    def get_completion(self, messages: list[Message]) -> Message:
        # 1. Create headers dict with api-key and Content-Type
        headers = {
            "api-key": self._api_key,
            "Content-Type": "application/json"
        }
        
        # 2. Create request_data dictionary
        request_data = {
            "messages": [msg.to_dict() for msg in messages]
        }
        
        # Print request for debugging (as per TODO #10)
        print(f"Request URL: {self._endpoint}")
        # Mask the API key for security
        masked_headers = headers.copy()
        if "api-key" in masked_headers:
            masked_headers["api-key"] = masked_headers["api-key"][:8] + "***"
        print(f"Request Headers: {masked_headers}")
        print(f"Request Data: {json.dumps(request_data, indent=2)}")
        
        # 3. Make POST request using requests.post()
        response = requests.post(
            url=self._endpoint,
            headers=headers,
            json=request_data,
            timeout=30
        )
        
        # Print response for debugging (as per TODO #10)
        print(f"Response Status: {response.status_code}")
        print(f"Response Text: {response.text}")
        
        # 5. If status code != 200 then raise HTTPError
        if response.status_code != 200:
            raise requests.HTTPError(f"HTTP {response.status_code}: {response.text}")
        
        # 4. Get content from response, print it and return message
        response_json = response.json()
        if not response_json.get("choices"):
            raise ValueError("No choices in response found")
        
        content = response_json["choices"][0]["message"]["content"]
        print(f"AI: {content}")
        
        return Message(role=Role.AI, content=content)

    async def stream_completion(self, messages: list[Message]) -> Message:
        # 1. Create headers dict with api-key and Content-Type
        headers = {
            "api-key": self._api_key,
            "Content-Type": "application/json"
        }
        
        # 2. Create request_data dictionary
        request_data = {
            "stream": True,
            "messages": [msg.to_dict() for msg in messages]
        }
        
        # Print request for debugging (as per TODO #10)
        print(f"Request URL: {self._endpoint}")
        # Mask the API key for security
        masked_headers = headers.copy()
        if "api-key" in masked_headers:
            masked_headers["api-key"] = masked_headers["api-key"][:8] + "***"
        print(f"Request Headers: {masked_headers}")
        print(f"Request Data: {json.dumps(request_data, indent=2)}")
        
        # 3. Create empty list called 'contents'
        contents = []
        
        print("AI: ", end="", flush=True)
        
        # 4. Create aiohttp.ClientSession() using 'async with' context manager
        async with aiohttp.ClientSession() as session:
            # 5. Make POST request using session.post()
            async with session.post(
                url=self._endpoint,
                json=request_data,
                headers=headers
            ) as response:
                
                # Print response status for debugging
                print(f"\nResponse Status: {response.status}")
                
                if response.status != 200:
                    response_text = await response.text()
                    raise aiohttp.ClientResponseError(
                        request_info=response.request_info,
                        history=response.history,
                        status=response.status,
                        message=response_text
                    )
                
                # 6. Get content from chunks
                async for line in response.content:
                    line_text = line.decode('utf-8').strip()
                    
                    # Skip empty lines
                    if not line_text:
                        continue
                    
                    # Check if line starts with 'data: '
                    if line_text.startswith('data: '):
                        data_part = line_text[6:]  # Remove 'data: ' prefix
                        
                        # Check for final chunk
                        if data_part == '[DONE]':
                            break
                        
                        try:
                            chunk_json = json.loads(data_part)
                            if chunk_json.get("choices") and len(chunk_json["choices"]) > 0:
                                delta = chunk_json["choices"][0].get("delta", {})
                                content = delta.get("content")
                                if content:
                                    print(content, end="", flush=True)
                                    contents.append(content)
                        except json.JSONDecodeError:
                            # Skip malformed JSON chunks
                            continue
        
        # Print empty row
        print()
        
        # Return Message with assistant role and collected content
        full_content = "".join(contents)
        return Message(role=Role.AI, content=full_content)

