from pydantic import BaseModel
from src.modules.addresses.contracts import (
    AddressSuggestion as AddressSuggestion,
    SearchText as SearchText,
)

class AddressSuggestionsResponse(BaseModel):
    data: list[AddressSuggestion]
