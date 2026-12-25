"""Джарвис как собеседник Assist."""
from __future__ import annotations

from typing import Literal

from homeassistant.components import conversation
from homeassistant.const import MATCH_ALL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import intent
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import YaJarvisError
from .coordinator import YaJarvisConfigEntry
from .entity import YaJarvisEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: YaJarvisConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([YaJarvisConversation(entry.runtime_data, "assistant")])


class YaJarvisConversation(YaJarvisEntity, conversation.ConversationEntity):
    @property
    def supported_languages(self) -> list[str] | Literal["*"]:
        return MATCH_ALL

    async def _async_handle_message(
        self, user_input: conversation.ConversationInput, chat_log: conversation.ChatLog
    ) -> conversation.ConversationResult:
        response = intent.IntentResponse(language=user_input.language)
        try:
            # Разговор помнит сама колонка, поэтому передаём только новую фразу.
            answer = await self.coordinator.client.ask(user_input.text) or "Готово."
        except YaJarvisError as e:
            response.async_set_error(intent.IntentResponseErrorCode.FAILED_TO_HANDLE, f"Джарвис не ответил: {e}")
            return conversation.ConversationResult(response, chat_log.conversation_id)
        chat_log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(agent_id=user_input.agent_id, content=answer)
        )
        response.async_set_speech(answer)
        return conversation.ConversationResult(response, chat_log.conversation_id)
