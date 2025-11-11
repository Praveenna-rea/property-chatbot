"""
Conversation Memory System - ChatGPT-style contextual memory
Stores conversation history and detects follow-up questions
"""

import json
import os
import hashlib
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path
import uuid
import re
import boto3
from concurrent.futures import ThreadPoolExecutor
from .logger import get_logger

logger = get_logger()


class ConversationMemory:
    """Manages conversation context and history for follow-up questions."""
    
    def __init__(self, storage_dir: str = "long_memory_logs", bedrock_client=None):
        """
        Initialize conversation memory.
        
        Args:
            storage_dir: Directory to store conversation logs
            bedrock_client: AWS Bedrock client for AI-based detection
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(exist_ok=True)
        
        self.current_session_id = self._generate_session_id()
        self.conversation_history: List[Dict] = []
        self.max_context_turns = 5  # Keep last 5 turns for context
        self.bedrock_client = bedrock_client or boto3.client('bedrock-runtime', region_name='ap-southeast-1')
        
        logger.info(f"Conversation memory initialized (session: {self.current_session_id})")
    
    def _generate_session_id(self) -> str:
        """Generate unique session ID based on timestamp."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_suffix = hashlib.md5(str(datetime.now().timestamp()).encode()).hexdigest()[:6]
        return f"session_{timestamp}_{random_suffix}"
    
    def add_turn(self, user_query: str, assistant_response: str, metadata: Dict = None):
        """
        Add a conversation turn to history.
        
        Args:
            user_query: User's question
            assistant_response: Assistant's response
            metadata: Optional metadata (execution time, projects found, etc.)
        """
        turn = {
            'timestamp': datetime.now().isoformat(),
            'user': user_query,
            'assistant': assistant_response,
            'metadata': metadata or {}
        }
        
        self.conversation_history.append(turn)
        
        # Auto-save after each turn
        self._save_conversation()
        
        logger.info(f"Added turn to conversation (total: {len(self.conversation_history)} turns)")
    
    def get_last_project_ids(self) -> Optional[list]:
        """Get project IDs from the last query (for follow-ups)."""
        if not self.conversation_history:
            return None
        
        last_turn = self.conversation_history[-1]
        return last_turn.get('metadata', {}).get('project_ids')
    
    def get_context(self, current_query: str, max_turns: int = None) -> str:
        """
        Get conversation context for the current query.
        
        Args:
            current_query: Current user query
            max_turns: Maximum number of previous turns to include (default: self.max_context_turns)
            
        Returns:
            Formatted conversation context string
        """
        if not self.conversation_history:
            return ""
        
        # Check if query is a follow-up
        if not self._is_followup_question(current_query):
            logger.info("Query appears independent - not using conversation context")
            return ""
        
        max_turns = max_turns or self.max_context_turns
        recent_history = self.conversation_history[-max_turns:]
        
        context_parts = ["CONVERSATION HISTORY (for context):"]
        
        for i, turn in enumerate(recent_history, 1):
            # Truncate long responses for context
            user_text = turn['user']
            assistant_text = turn['assistant'][:500] + "..." if len(turn['assistant']) > 500 else turn['assistant']
            
            context_parts.append(f"\nTurn {i}:")
            context_parts.append(f"User: {user_text}")
            context_parts.append(f"Assistant: {assistant_text}")
        
        context_parts.append("\n---END CONVERSATION HISTORY---\n")
        
        logger.info(f"Including {len(recent_history)} previous turns as context")
        return "\n".join(context_parts)
    
    def analyze_query_intent(self, query: str) -> Tuple[bool, bool, Optional[str]]:
        """
        AI-powered query analysis (no hardcoded patterns).
        
        Returns:
            Tuple of (is_followup, is_comparison, comparison_property_name)
            - is_followup: True if referencing previous context
            - is_comparison: True if comparing with new property
            - comparison_property_name: Name of new property to compare with (if any)
        
        Examples:
            "give listings for this" → (True, False, None)
            "compare this with marina one" → (True, True, "marina one")
            "show me robinson suites" → (False, False, None)
        """
        if not self.conversation_history:
            return (False, False, None)
        
        last_turn = self.conversation_history[-1]
        last_query = last_turn['user']
        
        # Use Claude for intelligent detection (parallel with timeout)
        prompt = f"""Analyze if current query is a FOLLOW-UP or NEW independent query.

PREVIOUS QUERY: {last_query}

CURRENT QUERY: {query}

RULES:
A query is FOLLOW-UP only if:
- Asks for MORE data on SAME properties (e.g., "show listings", "what are transactions")
- Uses pronouns referencing previous (e.g., "this", "it", "them", "these")
- Comparison with new property (e.g., "compare with Marina One")

A query is NEW/INDEPENDENT if:
- Asks for MORE/ADDITIONAL properties (e.g., "give more", "show more options", "more condos")
- Has DIFFERENT search criteria (location, district, property type, price range)
- Specifies COMPLETE new search parameters
- User is rejecting previous results ("no", "instead", "actually")
- Different area (D9 vs D15, Tampines vs Orchard)
- Different filters (price range, property type, etc.)

CRITICAL: 
- "give more", "show more", "more options" = INDEPENDENT (user wants MORE properties, not more data)
- If query has SPECIFIC NEW CRITERIA, it's INDEPENDENT, not follow-up!

Examples:
FOLLOW-UP:
- Previous: "Marina One" | Current: "give listings for this" → FOLLOW-UP
- Previous: "properties in D9" | Current: "show me transactions" → FOLLOW-UP
- Previous: "The Pinnacle" | Current: "compare with marina one" → FOLLOW-UP (comparison)

INDEPENDENT:
- Previous: "condos in punggol" | Current: "give more" → INDEPENDENT (wants MORE properties)
- Previous: "condos in punggol" | Current: "show more options" → INDEPENDENT (wants MORE properties)
- Previous: "properties in D9" | Current: "show me condos in D15 between $500k-$1M" → INDEPENDENT (different district, specific criteria)
- Previous: "hdbs in tampines" | Current: "condos in orchard" → INDEPENDENT (different location and type)
- Previous: "The Pinnacle" | Current: "what about Robinson Suites" → INDEPENDENT (different project)
- Previous: "commercial properties" | Current: "no, show me residential" → INDEPENDENT (rejection)

Respond in JSON:
{{
  "is_followup": true/false,
  "is_comparison": true/false,
  "new_property": "property name or null"
}}

Respond with ONLY valid JSON, no explanation."""

        try:
            # Call Claude with timeout
            response = self.bedrock_client.invoke_model(
                modelId='anthropic.claude-3-haiku-20240307-v1:0',  # Fast model
                body=json.dumps({
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 100,
                    "messages": [{
                        "role": "user",
                        "content": prompt
                    }],
                    "temperature": 0
                })
            )
            
            result = json.loads(response['body'].read())
            content = result['content'][0]['text'].strip()
            
            # Parse JSON response
            analysis = json.loads(content)
            
            is_followup = analysis.get('is_followup', False)
            is_comparison = analysis.get('is_comparison', False)
            new_property = analysis.get('new_property')
            
            logger.info(f"AI Analysis: followup={is_followup}, comparison={is_comparison}, new_property={new_property}")
            
            return (is_followup, is_comparison, new_property)
            
        except Exception as e:
            logger.warning(f"AI detection failed, using fallback: {e}")
            return self._fallback_detection(query)
    
    def _fallback_detection(self, query: str) -> Tuple[bool, bool, Optional[str]]:
        """Fallback pattern-based detection if AI fails."""
        query_lower = query.lower()
        
        # Check for SPECIFIC NEW CRITERIA first (these indicate independent query)
        new_criteria_patterns = [
            r'\b(no|not|instead|actually|rather)\b',  # Rejection words
            r'\bbetween\s+\$?\d+[kK]?\s*(?:to|-|and)\s*\$?\d+[kK]?\b',  # Price range
            r'\bunder\s+\$?\d+[kK]?\b',  # Price upper limit
            r'\bover\s+\$?\d+[kK]?\b',  # Price lower limit
            r'\b(d\d{1,2}|district\s*\d{1,2})\b',  # Specific district
            r'\b(ccr|rcr|ocr)\b',  # Specific region
            r'\b(in|at|near)\s+[a-z]{4,}\b',  # Specific location
        ]
        
        # If query has specific criteria, check if it's DIFFERENT from last query
        has_specific_criteria = False
        for pattern in new_criteria_patterns:
            if re.search(pattern, query_lower):
                has_specific_criteria = True
                # Check if same criteria in previous query
                if self.conversation_history:
                    last_query = self.conversation_history[-1]['user'].lower()
                    if not re.search(pattern, last_query):
                        logger.info(f"Fallback: NEW criteria detected (pattern: {pattern}) - INDEPENDENT")
                        return (False, False, None)
        
        # If has specific criteria AND different from last, it's independent
        if has_specific_criteria:
            logger.info("Fallback: Different specific criteria - INDEPENDENT")
            return (False, False, None)
        
        # Strong follow-up signals
        if re.search(r'\b(this|that|it|them)\b', query_lower):
            # Check if comparison
            comp_match = re.search(r'compar[e|ing].*(?:with|to|and|versus)\s+([a-zA-Z\s]+)', query_lower)
            if comp_match:
                new_property = comp_match.group(1).strip()
                logger.info(f"Fallback: Comparison detected with '{new_property}'")
                return (True, True, new_property)
            
            logger.info("Fallback: Follow-up detected")
            return (True, False, None)
        
        # Short queries (but not if they're corrections)
        if len(query_lower.split()) <= 3:
            logger.info("Fallback: Short query (follow-up)")
            return (True, False, None)
        
        logger.info("Fallback: Independent query")
        return (False, False, None)
    
    def _is_followup_question(self, query: str) -> bool:
        """
        ChatGPT-level smart follow-up detection.
        
        Strategy (priority order):
        1. STRONG follow-up signals → Always follow-up
        2. NEW TOPIC signals → Always new search
        3. Ambiguous → Default to follow-up (safer for UX)
        
        Args:
            query: User query to analyze
            
        Returns:
            True if query appears to be a follow-up
        """
        if not self.conversation_history:
            return False
        
        query_lower = query.lower().strip()
        
        # ===== PRIORITY 1: STRONG FOLLOW-UP SIGNALS (Always follow-up) =====
        strong_followup_patterns = [
            # Pronouns (clear reference to previous context)
            r'\b(it|that|this|these|those|them|they)\b',
            # Request for MORE of same data
            r'\b(more|additional|further|detailed|detail|expand)\b',
            # Reference words
            r'\b(also|too|as well|same)\b',
            # Direct references
            r'\b(previous|last|earlier|above)\b',
        ]
        
        for pattern in strong_followup_patterns:
            if re.search(pattern, query_lower):
                logger.info(f"STRONG follow-up signal detected: {pattern}")
                return True
        
        # ===== PRIORITY 2: NEW TOPIC SIGNALS (Always new search) =====
        # Only check these if no strong follow-up signal was found
        
        # Check for district codes (D01-D28)
        district_match = re.search(r'\b(?:d|district\s*)(\d{1,2})\b', query_lower)
        if district_match:
            district_num = district_match.group(1)
            # Check if same district as previous query
            if self.conversation_history:
                last_query = self.conversation_history[-1]['user'].lower()
                if district_num not in last_query:
                    logger.info(f"NEW district detected (D{district_num}) - NOT a follow-up")
                    return False
        
        # Check for region codes (CCR/RCR/OCR)
        region_match = re.search(r'\b(ccr|rcr|ocr)\b', query_lower)
        if region_match:
            region = region_match.group(1).upper()
            if self.conversation_history:
                last_query = self.conversation_history[-1]['user'].lower()
                if region.lower() not in last_query:
                    logger.info(f"NEW region detected ({region}) - NOT a follow-up")
                    return False
        
        # Check for NEW location keywords (but not if asking for same location)
        location_patterns = [
            r'\b(in|at|near)\s+([a-z]{4,})\b',  # "in yishun", "near marina"
        ]
        
        for pattern in location_patterns:
            match = re.search(pattern, query_lower)
            if match:
                location = match.group(2)
                # Check if same location as previous
                if self.conversation_history:
                    last_query = self.conversation_history[-1]['user'].lower()
                    if location not in last_query:
                        logger.info(f"NEW location detected ({location}) - NOT a follow-up")
                        return False
        
        # Check for comparison with DIFFERENT property
        comparison_patterns = [
            r'\b(compare|versus|vs)\s+(?:with|to|and)\s+([a-z\s]{4,})',
        ]
        
        for pattern in comparison_patterns:
            match = re.search(pattern, query_lower)
            if match:
                logger.info("Comparison query - NEW topic")
                return False
        
        # Check for specific property names (capitalized) that are NEW
        # Only if query starts with property name (like "robinson suites transactions")
        if query and query[0].isupper():
            # Extract potential property name (first 2-3 capitalized words)
            words = query.split()
            if len(words) >= 2 and words[0][0].isupper() and words[1][0].isupper():
                property_name = f"{words[0]} {words[1]}"
                # Check if different from previous query
                if self.conversation_history:
                    last_query = self.conversation_history[-1]['user']
                    if property_name.lower() not in last_query.lower():
                        logger.info(f"NEW property name detected ({property_name}) - NOT a follow-up")
                        return False
        
        # ===== PRIORITY 3: SOFT FOLLOW-UP SIGNALS =====
        soft_followup_patterns = [
            # Data type requests (likely follow-up if no new location)
            r'^(show|give|get|fetch)\s+(me\s+)?(listing|transaction|rental|price|psf|amenities)',
            # Comparative (if no new entity mentioned)
            r'\b(other|another)\b',
            # "What about" + data type
            r'^(what about|how about)\s+(listing|transaction|rental|price)',
        ]
        
        for pattern in soft_followup_patterns:
            if re.search(pattern, query_lower):
                logger.info(f"Soft follow-up signal detected: {pattern}")
                return True
        
        # ===== PRIORITY 4: SHORT QUERIES =====
        # Short queries are likely follow-ups unless they're complete sentences
        word_count = len(query_lower.split())
        if word_count <= 3:
            # Exclude if it's a complete property name or location
            if word_count == 2 and query[0].isupper():
                logger.info("Short query is property name - NEW topic")
                return False
            
            logger.info(f"Short query ({word_count} words) - likely follow-up")
            return True
        
        # ===== DEFAULT: If ambiguous, treat as independent =====
        # This handles queries like "show me condos in district 10" 
        # which are complete, specific requests
        logger.info("Query appears independent (complete request)")
        return False
    
    def clear_context(self):
        """Clear conversation context (start fresh conversation)."""
        if self.conversation_history:
            # Save current conversation before clearing
            self._save_conversation()
        
        # Start new session
        self.current_session_id = self._generate_session_id()
        self.conversation_history = []
        
        logger.info(f"Conversation context cleared (new session: {self.current_session_id})")
    
    def _save_conversation(self):
        """Save conversation history to disk."""
        if not self.conversation_history:
            return
        
        filepath = self.storage_dir / f"{self.current_session_id}.json"
        
        conversation_data = {
            'session_id': self.current_session_id,
            'created_at': self.conversation_history[0]['timestamp'],
            'updated_at': datetime.now().isoformat(),
            'turn_count': len(self.conversation_history),
            'history': self.conversation_history
        }
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(conversation_data, f, indent=2, ensure_ascii=False)
            
            logger.debug(f"Conversation saved: {filepath}")
        except Exception as e:
            logger.error(f"Failed to save conversation: {e}")
    
    def load_conversation(self, session_id: str) -> bool:
        """
        Load a previous conversation session.
        
        Args:
            session_id: Session ID to load
            
        Returns:
            True if loaded successfully
        """
        filepath = self.storage_dir / f"{session_id}.json"
        
        if not filepath.exists():
            logger.warning(f"Session not found: {session_id}")
            return False
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            self.current_session_id = data['session_id']
            self.conversation_history = data['history']
            
            logger.info(f"Loaded conversation: {session_id} ({len(self.conversation_history)} turns)")
            return True
        except Exception as e:
            logger.error(f"Failed to load conversation: {e}")
            return False
    
    def list_sessions(self, limit: int = 10) -> List[Dict]:
        """
        List recent conversation sessions.
        
        Args:
            limit: Maximum number of sessions to return
            
        Returns:
            List of session metadata
        """
        sessions = []
        
        for filepath in sorted(self.storage_dir.glob("session_*.json"), reverse=True)[:limit]:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Get first user query as preview
                first_query = data['history'][0]['user'] if data['history'] else "Empty session"
                
                sessions.append({
                    'session_id': data['session_id'],
                    'created_at': data['created_at'],
                    'turn_count': data['turn_count'],
                    'preview': first_query[:100]
                })
            except Exception as e:
                logger.error(f"Failed to read session {filepath}: {e}")
        
        return sessions
    
    def get_summary(self) -> Dict:
        """Get summary of current conversation."""
        if not self.conversation_history:
            return {
                'session_id': self.current_session_id,
                'turn_count': 0,
                'status': 'empty'
            }
        
        return {
            'session_id': self.current_session_id,
            'turn_count': len(self.conversation_history),
            'created_at': self.conversation_history[0]['timestamp'],
            'last_updated': self.conversation_history[-1]['timestamp'],
            'first_query': self.conversation_history[0]['user'],
            'status': 'active'
        }


# Example usage
if __name__ == "__main__":
    memory = ConversationMemory()
    
    # Test conversation
    memory.add_turn(
        "What are the recent transactions for Normanton Park?",
        "Here are the recent transactions: Unit 05-14: $1.85M..."
    )
    
    memory.add_turn(
        "What about listings?",  # Follow-up
        "Here are the listings: 3BR at $2.1M..."
    )
    
    # Get context
    context = memory.get_context("How much is that?")
    print(context)
    
    # List sessions
    sessions = memory.list_sessions()
    print(f"\nRecent sessions: {len(sessions)}")
    for s in sessions:
        print(f"  {s['session_id']}: {s['preview']}")
