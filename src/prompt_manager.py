"""
Prompt template management for AHEAD Foundation Research Application
"""
import logging
import os
from typing import Dict, List, Optional

from src.exceptions import FileOperationError, PromptValidationError


class PromptManager:
    """Manages prompt template loading and customization"""

    def __init__(self, template_path: str, required_placeholders: Optional[List[str]] = None):
        """
        Initialize prompt manager

        Args:
            template_path: Path to prompt template file
            required_placeholders: List of required template placeholders (without braces)
        """
        self.template_path = template_path
        self.required_placeholders = required_placeholders or [
            'FOUNDATION_NAME',
            'ALIASES_IF_ANY'
        ]
        self.template = None
        self.logger = logging.getLogger('ahead_foundations')

    def load_template(self):
        """
        Load prompt template from file

        Returns:
            str: Template content

        Raises:
            FileOperationError: If template file doesn't exist or can't be read
            PromptValidationError: If template is missing required placeholders
        """
        if not os.path.exists(self.template_path):
            raise FileOperationError(
                f"Prompt template file not found. "
                f"Please ensure the template file exists at the specified path. "
                f"Expected location: {self.template_path}",
                file_path=self.template_path,
                operation="read"
            )

        try:
            with open(self.template_path, 'r', encoding='utf-8') as f:
                self.template = f.read()
        except Exception as e:
            raise FileOperationError(
                f"Failed to read prompt template file: {str(e)}. "
                f"Please check file permissions and encoding.",
                file_path=self.template_path,
                operation="read"
            )

        self.logger.debug(f"Loaded template from {self.template_path} ({len(self.template)} chars)")

        # Validate template has required placeholders
        missing_placeholders = []
        for placeholder in self.required_placeholders:
            token = f'{{{{{placeholder}}}}}'
            if token not in self.template:
                missing_placeholders.append(placeholder)

        if missing_placeholders:
            raise PromptValidationError(
                f"Prompt template is missing required placeholders: {', '.join(missing_placeholders)}. "
                f"Please update the template file to include all required placeholders. "
                f"Template path: {self.template_path}",
                missing_placeholders=missing_placeholders,
                template_path=self.template_path
            )

        return self.template

    def render(self, placeholders: Dict[str, str]) -> str:
        """
        Render the prompt template with placeholder substitutions.

        Args:
            placeholders: Mapping of placeholder name -> replacement value

        Returns:
            str: Rendered prompt
        """
        if self.template is None:
            self.load_template()

        prompt = self.template
        for key, value in placeholders.items():
            prompt = prompt.replace(f'{{{{{key}}}}}', value)

        return prompt

    def prepare_prompt(self, foundation_name, aliases='', website=''):
        """
        Prepare customized prompt for a foundation

        Args:
            foundation_name: Name of the foundation
            aliases: Optional aliases (comma-separated or empty string)
            website: Optional official website URL (empty string if unknown)

        Returns:
            str: Customized prompt
        """
        website_value = website.strip() if website else 'Not Provided'
        prompt = self.render({
            'FOUNDATION_NAME': foundation_name,
            'ALIASES_IF_ANY': aliases,
            'FOUNDATION_WEBSITE': website_value
        })

        self.logger.debug(
            f"Prepared prompt for '{foundation_name}' (aliases: '{aliases}', website: '{website}')"
        )

        return prompt
