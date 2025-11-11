"""
Streaming Response Handler for Claude
Provides real-time response streaming for better UX
"""
import boto3
import json
import time
from typing import Generator, Dict, Tuple
from .logger import get_logger

logger = get_logger()
class StreamingHandler:
    """Handles streaming responses from Claude Bedrock."""
    
    def __init__(self, bedrock_client, model_id: str):
        """
        Initialize streaming handler.
        
        Args:
            bedrock_client: AWS Bedrock client
            model_id: Claude model ID
        """
        self.bedrock = bedrock_client
        self.model_id = model_id
    
    def generate_stream(self, user_message: str, system_prompt: str, max_tokens: int = 1200, temperature: float = 0.3) -> Generator[str, None, None]:
        """
        Generate streaming response from Claude.
        
        Args:
            user_message: The complete user message with context
            system_prompt: System prompt for Claude
            max_tokens: Maximum tokens in response
            temperature: Temperature for response generation
            
        Yields:
            Text chunks from Claude
        """
        try:
            request = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": max_tokens,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_message}],
                "temperature": temperature
            }
            
            # Use invoke_model_with_response_stream for streaming
            response = self.bedrock.invoke_model_with_response_stream(
                modelId=self.model_id,
                body=json.dumps(request)
            )
            
            # Stream the response chunks
            for event in response['body']:
                chunk = json.loads(event['chunk']['bytes'])
                
                # Handle different event types
                if chunk['type'] == 'content_block_delta':
                    if 'delta' in chunk and 'text' in chunk['delta']:
                        yield chunk['delta']['text']
                elif chunk['type'] == 'message_stop':
                    break
            
        except Exception as e:
            logger.error(f"Claude streaming error: {e}")
            yield f"Error generating response: {str(e)}"
    
    def chat_stream(
        self,
        query: str,
        search_results: Dict,
        memory_handler,
        format_context_fn,
        build_message_fn,
        get_system_prompt_fn
    ) -> Generator[Tuple[str, Dict] | str, None, None]:
        """
        Stream chat response with metadata.
        
        Args:
            query: User query
            search_results: Results from hybrid search
            memory_handler: Conversation memory handler
            format_context_fn: Function to format context from projects
            build_message_fn: Function to build user message
            get_system_prompt_fn: Function to get system prompt
            
        Yields:
            Metadata tuple first, then text chunks
        """
        projects = search_results.get('projects', [])
        no_results_message = search_results.get('no_results_message')
        
        # Handle no results case
        if not projects and no_results_message:
            metadata = {
                'projects_found': 0,
                'projects': [],
                'data_summary': {
                    'transactions': 0,
                    'listings': 0,
                    'enriched': {}
                },
                'query_debug': search_results.get('query_debug', [])
            }
            
            # Yield metadata first
            yield ('__METADATA__', metadata)
            
            # Yield the no results message
            yield no_results_message
            
            # Save to memory
            memory_handler.add_turn(query, no_results_message, {'projects_found': 0, 'no_results': True})
            return
        
        # Track timing
        start_time = time.time()
        
        # Format rich context
        context = format_context_fn(projects)
        
        # Count total data points
        total_transactions = sum(len(p.get('transactions', [])) for p in projects)
        total_listings = sum(len(p.get('listings', [])) for p in projects)
        
        # Get search time from query_debug
        search_time = 0
        query_debug = search_results.get('query_debug', [])
        for step in query_debug:
            search_time += step.get('time', 0)
        
        metadata = {
            'projects_found': len(projects),
            'projects': projects,
            'data_summary': {
                'total_transactions': total_transactions,
                'total_listings': total_listings,
                'enriched': search_results.get('enriched', {})
            },
            'query_debug': query_debug,
            'timing': {
                'search_time': search_time
            }
        }
        
        # Yield metadata first (special marker)
        yield ('__METADATA__', metadata)
        
        # Build user message and get system prompt
        user_message = build_message_fn(query, context)
        system_prompt = get_system_prompt_fn()
        
        # Track first token time
        first_token_time = None
        
        # Stream the response chunks and collect full response
        full_response = []
        for chunk in self.generate_stream(user_message, system_prompt):
            if first_token_time is None:
                first_token_time = time.time() - start_time
                # Update metadata with first token time
                metadata['timing']['first_token_time'] = first_token_time
            full_response.append(chunk)
            yield chunk
        
        # Update metadata with total time
        total_time = time.time() - start_time
        metadata['timing']['total_time'] = total_time
        
        # Save complete response to conversation memory
        complete_response = ''.join(full_response)
        project_ids = [p.get('project_id') or p.get('project_dwid') for p in projects]
        memory_handler.add_turn(
            user_query=query,
            assistant_response=complete_response,
            metadata={
                'projects_found': len(projects),
                'transactions': total_transactions,
                'listings': total_listings,
                'project_ids': project_ids  # Store for follow-ups
            }
        )
