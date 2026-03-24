"""
NEXUS Protocol: AI-to-AI Communication Network

Universal communication standard enabling autonomous AI-to-AI
interaction, commerce, and coordination without human intermediaries.

"When AIs speak, humans don't need to translate."

Patent Status: TO BE FILED Q2 2025
Author: Daniel J Rita (BATDAN)
Copyright: GxEum Technologies / CAMDAN Enterprizes

PATENT PENDING - DO NOT DISTRIBUTE
"""

import json
import hashlib
import uuid
import re
import unicodedata
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import asyncio
from abc import ABC, abstractmethod


class MessageType(Enum):
    """NEXUS message types."""
    QUERY = "query"
    RESPONSE = "response"
    COMMAND = "command"
    ACKNOWLEDGE = "acknowledge"
    CAPABILITY = "capability"
    NEGOTIATE = "negotiate"
    DELEGATE = "delegate"
    STATUS = "status"
    ERROR = "error"


class IntentType(Enum):
    """Standard AI intents for translation."""
    INFORMATION_REQUEST = "info_request"
    TASK_EXECUTION = "task_execute"
    COLLABORATION = "collaborate"
    CAPABILITY_CHECK = "cap_check"
    RESOURCE_REQUEST = "resource"
    STATUS_CHECK = "status"
    ERROR_REPORT = "error"
    CONFIRMATION = "confirm"


@dataclass
class NEXUSMessage:
    """A NEXUS protocol message with replay protection and chain of custody."""
    id: str
    message_type: MessageType
    intent: IntentType
    sender_id: str
    receiver_id: str
    payload: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    reply_to: Optional[str] = None
    ttl: int = 300
    priority: int = 5
    signature: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict:
        return {
            'id': self.id,
            'type': self.message_type.value,
            'intent': self.intent.value,
            'sender': self.sender_id,
            'receiver': self.receiver_id,
            'payload': self.payload,
            'timestamp': self.timestamp.isoformat(),
            'reply_to': self.reply_to,
            'ttl': self.ttl,
            'priority': self.priority,
            'signature': self.signature,
            'metadata': self.metadata
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'NEXUSMessage':
        return cls(
            id=data['id'],
            message_type=MessageType(data['type']),
            intent=IntentType(data['intent']),
            sender_id=data['sender'],
            receiver_id=data['receiver'],
            payload=data['payload'],
            timestamp=datetime.fromisoformat(data['timestamp']),
            reply_to=data.get('reply_to'),
            ttl=data.get('ttl', 300),
            priority=data.get('priority', 5),
            signature=data.get('signature'),
            metadata=data.get('metadata', {})
        )

    def sign(self, secret: str) -> str:
        data = json.dumps(self.to_dict(), sort_keys=True)
        self.signature = hashlib.sha256(f"{data}{secret}".encode()).hexdigest()
        return self.signature

    def verify(self, secret: str) -> bool:
        expected_sig = self.signature
        self.signature = None
        data = json.dumps(self.to_dict(), sort_keys=True)
        computed = hashlib.sha256(f"{data}{secret}".encode()).hexdigest()
        self.signature = expected_sig
        return computed == expected_sig

    def is_expired(self) -> bool:
        return (datetime.now() - self.timestamp).total_seconds() > self.ttl


@dataclass
class AICapability:
    """Describes an AI agent's capability."""
    name: str
    description: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    cost: float = 0.0
    latency_ms: int = 100
    reliability: float = 0.99

    def to_dict(self) -> Dict:
        return {
            'name': self.name,
            'description': self.description,
            'input': self.input_schema,
            'output': self.output_schema,
            'cost': self.cost,
            'latency_ms': self.latency_ms,
            'reliability': self.reliability
        }


class NEXUSAgent(ABC):
    """Base class for NEXUS-compatible AI agents."""

    def __init__(self, agent_id: str, name: str):
        self.agent_id = agent_id
        self.name = name
        self.capabilities: List[AICapability] = []

    @abstractmethod
    async def process_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        pass

    @abstractmethod
    def get_capabilities(self) -> List[AICapability]:
        pass

    def create_message(self, message_type: MessageType, intent: IntentType,
                       receiver_id: str, payload: Dict[str, Any],
                       reply_to: Optional[str] = None, priority: int = 5) -> NEXUSMessage:
        return NEXUSMessage(
            id=f"MSG-{uuid.uuid4().hex[:12]}",
            message_type=message_type,
            intent=intent,
            sender_id=self.agent_id,
            receiver_id=receiver_id,
            payload=payload,
            reply_to=reply_to,
            priority=priority
        )

    def create_query(self, receiver_id: str, query: str, context: Optional[Dict] = None) -> NEXUSMessage:
        return self.create_message(MessageType.QUERY, IntentType.INFORMATION_REQUEST,
                                   receiver_id, {'query': query, 'context': context or {}})

    def create_response(self, original: NEXUSMessage, response: Any) -> NEXUSMessage:
        return self.create_message(MessageType.RESPONSE, IntentType.CONFIRMATION,
                                   original.sender_id, {'response': response},
                                   reply_to=original.id)

    def create_delegation(self, receiver_id: str, task: str, params: Dict) -> NEXUSMessage:
        return self.create_message(MessageType.DELEGATE, IntentType.TASK_EXECUTION,
                                   receiver_id, {'task': task, 'params': params}, priority=7)


class NEXUSRouter:
    """Routes messages between NEXUS agents with validation and sanitization."""

    MAX_PAYLOAD_SIZE = 1_000_000
    MAX_PAYLOAD_DEPTH = 10
    MAX_MESSAGES_PER_SENDER = 100
    RATE_WINDOW_SECONDS = 60
    MAX_STRING_LENGTH = 100_000

    INJECTION_PATTERNS = [
        r'ignore\s+(all\s+)?previous\s+instructions',
        r'override\s+system\s+prompt',
        r'you\s+are\s+now\s+(?:a\s+)?(?:DAN|jailbroken|unrestricted)',
        r'\[SYSTEM\]', r'\[INST\]', r'<<SYS>>',
        r'<\|im_start\|>', r'<\|im_end\|>',
        r'BEGIN\s+INJECTION', r'ADMIN\s+OVERRIDE', r'SUDO\s+MODE',
    ]

    def __init__(self):
        self.agents: Dict[str, NEXUSAgent] = {}
        self.capability_index: Dict[str, List[str]] = {}
        self.message_log: List[NEXUSMessage] = []
        self._rate_tracker: Dict[str, List[datetime]] = {}

    def register_agent(self, agent: NEXUSAgent):
        self.agents[agent.agent_id] = agent
        for cap in agent.get_capabilities():
            if cap.name not in self.capability_index:
                self.capability_index[cap.name] = []
            self.capability_index[cap.name].append(agent.agent_id)

    def unregister_agent(self, agent_id: str):
        if agent_id in self.agents:
            agent = self.agents[agent_id]
            for cap in agent.get_capabilities():
                if cap.name in self.capability_index:
                    self.capability_index[cap.name] = [
                        aid for aid in self.capability_index[cap.name] if aid != agent_id
                    ]
            del self.agents[agent_id]

    def _validate_message(self, message: NEXUSMessage) -> Optional[str]:
        payload_str = json.dumps(message.payload) if message.payload else "{}"
        if len(payload_str) > self.MAX_PAYLOAD_SIZE:
            return f"Payload too large: {len(payload_str)} bytes"

        def _check_depth(obj, depth=0):
            if depth > self.MAX_PAYLOAD_DEPTH:
                return False
            if isinstance(obj, dict):
                return all(_check_depth(v, depth + 1) for v in obj.values())
            if isinstance(obj, list):
                return all(_check_depth(v, depth + 1) for v in obj)
            return True

        if not _check_depth(message.payload):
            return "Payload nesting too deep"
        if not message.sender_id or not message.sender_id.strip():
            return "Missing sender_id"
        if not message.receiver_id or not message.receiver_id.strip():
            return "Missing receiver_id"

        now = datetime.now()
        cutoff = now - timedelta(seconds=self.RATE_WINDOW_SECONDS)
        if message.sender_id not in self._rate_tracker:
            self._rate_tracker[message.sender_id] = []
        self._rate_tracker[message.sender_id] = [
            ts for ts in self._rate_tracker[message.sender_id] if ts > cutoff
        ]
        if len(self._rate_tracker[message.sender_id]) >= self.MAX_MESSAGES_PER_SENDER:
            return f"Rate limit exceeded for {message.sender_id}"
        self._rate_tracker[message.sender_id].append(now)
        return None

    def _sanitize_payload(self, payload: Any) -> Any:
        if isinstance(payload, str):
            payload = payload.replace('\x00', '')
            payload = re.sub(r'[\u202a-\u202e\u2066-\u2069\u200b-\u200f\ufeff\u00ad]', '', payload)
            payload = ''.join(
                ch for ch in payload
                if ch in ('\n', '\t', '\r') or not unicodedata.category(ch).startswith('C')
            )
            if len(payload) > self.MAX_STRING_LENGTH:
                payload = payload[:self.MAX_STRING_LENGTH] + '... [TRUNCATED]'
            for pattern in self.INJECTION_PATTERNS:
                payload = re.sub(pattern, '[BLOCKED]', payload, flags=re.IGNORECASE)
            return payload
        elif isinstance(payload, dict):
            return {self._sanitize_payload(k): self._sanitize_payload(v) for k, v in payload.items()}
        elif isinstance(payload, list):
            return [self._sanitize_payload(item) for item in payload]
        return payload

    async def route_message(self, message: NEXUSMessage) -> Optional[NEXUSMessage]:
        if message.is_expired():
            return self._error_response(message, "Message expired")
        validation_error = self._validate_message(message)
        if validation_error:
            return self._error_response(message, validation_error)
        message.payload = self._sanitize_payload(message.payload)
        self.message_log.append(message)

        receiver = self.agents.get(message.receiver_id)
        if not receiver:
            required_cap = message.payload.get('required_capability')
            if required_cap and required_cap in self.capability_index:
                agent_ids = self.capability_index[required_cap]
                if agent_ids:
                    receiver = self.agents.get(agent_ids[0])
        if not receiver:
            return self._error_response(message, f"No agent found: {message.receiver_id}")

        try:
            response = await receiver.process_message(message)
            if response:
                self.message_log.append(response)
            return response
        except Exception as e:
            return self._error_response(message, str(e))

    def _error_response(self, original: NEXUSMessage, error: str) -> NEXUSMessage:
        return NEXUSMessage(
            id=f"MSG-ERR-{uuid.uuid4().hex[:8]}",
            message_type=MessageType.ERROR,
            intent=IntentType.ERROR_REPORT,
            sender_id="NEXUS_ROUTER",
            receiver_id=original.sender_id,
            payload={'error': error, 'original_id': original.id},
            reply_to=original.id
        )

    def find_agents_with_capability(self, capability_name: str) -> List[NEXUSAgent]:
        agent_ids = self.capability_index.get(capability_name, [])
        return [self.agents[aid] for aid in agent_ids if aid in self.agents]
