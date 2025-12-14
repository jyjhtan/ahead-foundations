"""
Unit tests for utility functions (src/utils.py)

Focus on security testing for sanitize_filename to prevent directory traversal attacks.
"""
import pytest
from src.utils import sanitize_filename, format_timestamp, format_iso_timestamp


class TestSanitizeFilename:
    """Test suite for sanitize_filename function - security-focused"""

    # ==================== Security Tests ====================

    def test_prevents_directory_traversal_unix_style(self):
        """Test that Unix-style directory traversal is blocked"""
        malicious_inputs = [
            "../../../etc/passwd",
            "../../secret.txt",
            "../config",
            "./../../data",
        ]
        for input_name in malicious_inputs:
            result = sanitize_filename(input_name)
            # Should not contain any path components
            assert '/' not in result
            assert '\\' not in result
            assert '..' not in result
            # os.path.basename extracts just the final component
            # "../../../etc/passwd" -> "passwd"
            # "../../secret.txt" -> "secret.txt"
            assert result in ['passwd', 'secret.txt', 'config', 'data']

    def test_prevents_directory_traversal_windows_style(self):
        """Test that Windows-style directory traversal is blocked"""
        malicious_inputs = [
            "C:\\Windows\\System32\\config",
            "..\\..\\..\\Windows\\config",
            "D:\\sensitive\\data.txt",
        ]
        for input_name in malicious_inputs:
            result = sanitize_filename(input_name)
            # Should not contain any path components
            assert '/' not in result
            assert '\\' not in result
            assert ':' not in result  # Windows drive letter
            assert '..' not in result

    def test_prevents_mixed_path_separators(self):
        """Test that mixed Unix/Windows separators are blocked"""
        malicious_inputs = [
            "../folder\\file.txt",
            "..\\folder/file.txt",
            "/var/www\\config\\..\\secret",
        ]
        for input_name in malicious_inputs:
            result = sanitize_filename(input_name)
            assert '/' not in result
            assert '\\' not in result
            assert '..' not in result

    def test_handles_absolute_paths(self):
        """Test that absolute paths are reduced to just the filename"""
        test_cases = {
            "/etc/passwd": "passwd",
            "/var/log/app.log": "app.log",
            "C:\\Users\\Admin\\secret.txt": "secret.txt",
            "/home/user/documents/report.pdf": "report.pdf",
        }
        for input_path, expected in test_cases.items():
            result = sanitize_filename(input_path)
            assert result == expected

    def test_blocks_null_bytes(self):
        """Test that null bytes are removed (can cause security issues)"""
        malicious_inputs = [
            "file\x00.txt",
            "normal\x00\x00name",
        ]
        for input_name in malicious_inputs:
            result = sanitize_filename(input_name)
            assert '\x00' not in result

    def test_blocks_control_characters(self):
        """Test that control characters are removed"""
        malicious_inputs = [
            "file\n\r\t.txt",
            "name\x01\x02\x03",
        ]
        for input_name in malicious_inputs:
            result = sanitize_filename(input_name)
            # Should only contain safe characters
            assert '\n' not in result
            assert '\r' not in result
            assert '\t' not in result

    def test_prevents_hidden_file_creation(self):
        """Test that leading dots are removed (prevents hidden files)"""
        test_cases = [
            ".hidden",
            "..secret",
            "...config",
        ]
        for input_name in test_cases:
            result = sanitize_filename(input_name)
            # Should not start with a dot
            assert not result.startswith('.')

    def test_consecutive_dots_removed(self):
        """Test that consecutive dots are collapsed to prevent traversal"""
        test_cases = [
            "file..txt",
            "name...extension",
            "test....config",
        ]
        for input_name in test_cases:
            result = sanitize_filename(input_name)
            # Main security check: no consecutive dots
            assert '..' not in result
            # Result should have dots collapsed to single
            assert result.count('.') < input_name.count('.')

    # ==================== Basic Functionality Tests ====================

    def test_basic_filename_unchanged(self):
        """Test that a simple, valid filename passes through correctly"""
        valid_names = [
            "simple_file.txt",
            "document.pdf",
            "data_2024.csv",
        ]
        for name in valid_names:
            result = sanitize_filename(name)
            assert result == name.lower()  # Should be lowercased

    def test_spaces_converted_to_underscores(self):
        """Test that spaces are converted to underscores"""
        assert sanitize_filename("my document.txt") == "my_document.txt"
        assert sanitize_filename("test file name") == "test_file_name"

    def test_special_characters_removed(self):
        """Test that unsafe special characters are replaced with underscores"""
        test_cases = [
            "file@name!.txt",
            "document#2$.pdf",
            "test*file?.csv",
        ]
        for input_name in test_cases:
            result = sanitize_filename(input_name)
            # Special chars should be replaced
            assert '@' not in result
            assert '!' not in result
            assert '#' not in result
            assert '$' not in result
            assert '*' not in result
            assert '?' not in result
            # Should only contain safe characters
            assert all(c in 'abcdefghijklmnopqrstuvwxyz0123456789_-.' for c in result)

    def test_unicode_characters_handled(self):
        """Test that unicode characters are handled appropriately"""
        # ASCII alphanumeric should be kept
        assert sanitize_filename("file123.txt") == "file123.txt"

        # Non-ASCII should be replaced with underscores
        result = sanitize_filename("filé™.txt")
        # Unicode chars replaced with _, then collapsed
        assert 'é' not in result
        assert '™' not in result
        # Should have underscores in place of unicode
        assert '_' in result or result == "fil_.txt"

    def test_length_limit_enforced(self):
        """Test that filenames are truncated to max length"""
        long_name = "a" * 200 + ".txt"
        result = sanitize_filename(long_name)
        assert len(result) <= 100

    def test_length_limit_preserves_extension(self):
        """Test that extensions are preserved when truncating"""
        long_base = "a" * 200
        long_name = f"{long_base}.important"
        result = sanitize_filename(long_name)

        assert len(result) <= 100
        assert result.endswith('.important')

    def test_lowercase_conversion(self):
        """Test that filenames are converted to lowercase"""
        assert sanitize_filename("MyFile.TXT") == "myfile.txt"
        assert sanitize_filename("DOCUMENT.PDF") == "document.pdf"

    def test_leading_trailing_whitespace_removed(self):
        """Test that leading/trailing whitespace is stripped"""
        assert sanitize_filename("  file.txt  ") == "file.txt"
        assert sanitize_filename("\t\ndocument.pdf\n\t") == "document.pdf"

    # ==================== Edge Cases ====================

    def test_empty_string_raises_error(self):
        """Test that empty string raises ValueError"""
        with pytest.raises(ValueError, match="cannot be empty"):
            sanitize_filename("")

    def test_none_raises_error(self):
        """Test that None raises ValueError"""
        with pytest.raises(ValueError, match="cannot be empty"):
            sanitize_filename(None)

    def test_non_string_raises_error(self):
        """Test that non-string input raises ValueError"""
        with pytest.raises(ValueError, match="non-string"):
            sanitize_filename(123)
        with pytest.raises(ValueError, match="non-string"):
            sanitize_filename(['file.txt'])

    def test_only_special_characters_raises_error(self):
        """Test that a string with only invalid characters raises error"""
        with pytest.raises(ValueError, match="empty"):
            sanitize_filename("@#$%^&*()")
        with pytest.raises(ValueError, match="empty"):
            sanitize_filename("///")

    def test_extension_only_handled(self):
        """Test files that are just extensions"""
        # Just an extension with leading dot should be handled
        result = sanitize_filename("file.txt")
        assert result == "file.txt"

    def test_no_extension_handled(self):
        """Test files without extensions"""
        assert sanitize_filename("README") == "readme"
        assert sanitize_filename("Makefile") == "makefile"

    def test_multiple_extensions_preserved(self):
        """Test that multiple extensions are preserved"""
        assert sanitize_filename("archive.tar.gz") == "archive.tar.gz"
        assert sanitize_filename("data.backup.json") == "data.backup.json"

    # ==================== Real-World Foundation Names ====================

    def test_foundation_names_sanitized_correctly(self):
        """Test with real-world foundation names"""
        test_cases = {
            "The Wellcome Trust": "the_wellcome_trust",
            "Bill & Melinda Gates Foundation": "bill_melinda_gates_foundation",  # & becomes _
            "Rockefeller Foundation": "rockefeller_foundation",
            "Carnegie Corporation of New York": "carnegie_corporation_of_new_york",
        }
        for input_name, expected in test_cases.items():
            result = sanitize_filename(input_name)
            # Check no dangerous characters remain
            assert '/' not in result
            assert '\\' not in result
            assert '..' not in result
            # Should only contain safe characters
            assert all(c in 'abcdefghijklmnopqrstuvwxyz0123456789_-.' for c in result)

    def test_foundation_with_special_chars(self):
        """Test foundation names with special characters"""
        test_cases = {
            "Open Society Foundations (OSF)": "open_society_foundations_osf",
            "The Pew Charitable Trusts": "the_pew_charitable_trusts",
            "MacArthur Foundation": "macarthur_foundation",
        }
        for input_name, expected in test_cases.items():
            result = sanitize_filename(input_name)
            assert result == expected


class TestTimestampFunctions:
    """Test suite for timestamp utility functions"""

    def test_format_timestamp_returns_string(self):
        """Test that format_timestamp returns a string"""
        result = format_timestamp()
        assert isinstance(result, str)

    def test_format_timestamp_correct_format(self):
        """Test that timestamp has correct format YYYYMMDD_HHMMSS"""
        result = format_timestamp()
        assert len(result) == 15  # YYYYMMDD_HHMMSS
        assert result[8] == '_'
        assert result[:8].isdigit()
        assert result[9:].isdigit()

    def test_format_iso_timestamp_returns_string(self):
        """Test that format_iso_timestamp returns a string"""
        result = format_iso_timestamp()
        assert isinstance(result, str)

    def test_format_iso_timestamp_contains_separator(self):
        """Test that ISO timestamp contains T separator"""
        result = format_iso_timestamp()
        assert 'T' in result or ' ' in result  # ISO format has T between date and time
