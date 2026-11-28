# Contributing to Trackly

Thank you for considering contributing to Trackly! This document provides guidelines and instructions for contributing to the project.

## Code of Conduct

By participating in this project, you agree to maintain a respectful and inclusive environment for all contributors.

## How to Contribute

### Reporting Bugs

If you find a bug, please create an issue on GitHub with:

1. **Clear Title**: Describe the issue concisely
2. **Description**: Detailed explanation of the problem
3. **Steps to Reproduce**: 
   - List the exact steps to reproduce the issue
   - Include code samples if applicable
4. **Expected Behavior**: What you expected to happen
5. **Actual Behavior**: What actually happened
6. **Environment**:
   - OS (Windows/Linux) and version
   - Python version
   - Trackly version
   - Any relevant configuration

### Suggesting Features

Feature requests are welcome! Please include:

1. **Use Case**: Why is this feature needed?
2. **Proposed Solution**: How do you envision it working?
3. **Alternatives**: Any alternative solutions you've considered
4. **Additional Context**: Screenshots, mockups, or examples

### Pull Requests

1. **Fork the Repository**
   Use GitHub's Fork button, then clone your fork:
   ```bash
   git clone https://github.com/YOUR_USERNAME/App-Time-Tracker.git
   cd App-Time-Tracker
   ```

2. **Create a Branch**
   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

3. **Make Your Changes**
   - Follow the coding standards (see below)
   - Add tests if applicable
   - Update documentation as needed

4. **Test Your Changes**
   Use Python 3.11 or higher.
   ```bash
   python -m venv venv
   # Windows PowerShell:
   .\venv\Scripts\Activate.ps1
   # Linux:
   # source venv/bin/activate

   pip install -r requirements.txt

   # Install in development mode
   pip install -e ".[dev]"
   python -m pytest
   python -m ruff check . --select E9,F63,F7,F82
   python -m compileall -q trackly.py trackly_daemon.py backend cli
   
   # Test the functionality
   trackly help
   trackly sysinfo
   trackly start
   trackly status
   trackly today
   trackly stop
   ```

   The automated suite uses temporary storage. Manual `trackly start` commands use
   your normal profile and sample your desktop. For isolated installed-package
   verification, run `.audit/verify_cli.py` with the test environment's Python from
   outside the checkout. It creates temporary data and startup paths, but still
   samples foreground app names.

5. **Commit Your Changes**
   ```bash
   git add .
   git commit -m "Add feature: brief description"
   ```
   
   Use clear commit messages:
   - `Add feature: description` for new features
   - `Fix: description` for bug fixes
   - `Docs: description` for documentation
   - `Refactor: description` for code refactoring
   - `Security: description` for security improvements

6. **Push and Create PR**
   ```bash
   git push origin feature/your-feature-name
   ```
   Then create a pull request on GitHub.

## Coding Standards

### Python Style Guide

- Follow PEP 8 style guidelines
- Use 4 spaces for indentation (no tabs)
- Maximum line length: 100 characters
- Use descriptive variable names

### Type Hints

Always include type hints for function parameters and return values:

```python
def format_duration(seconds: float) -> str:
    """Format seconds into human-readable duration"""
    # implementation
```

### Documentation

- Add docstrings to all functions, classes, and modules
- Use Google-style docstrings format:

```python
def example_function(param1: str, param2: int) -> bool:
    """
    Brief description of the function.
    
    Args:
        param1: Description of param1
        param2: Description of param2
    
    Returns:
        Description of return value
    
    Raises:
        ValueError: When param2 is negative
    """
    # implementation
```

### Error Handling

- Use try-except blocks for operations that might fail
- Provide meaningful error messages
- Log errors appropriately
- Never use bare `except:` clauses

```python
try:
    result = risky_operation()
except SpecificException as e:
    console.print(f"[red]Error: {e}[/red]")
    return None
```

### Security

- Validate all user inputs
- Sanitize file paths and filenames
- Never execute user input as code
- Use secure subprocess calls
- Check file sizes before loading
- Prevent path traversal attacks

## Project Structure

```
App-Time-Tracker/
|-- backend/          # Core tracking logic
|   |-- tracker.py
|   |-- storage.py
|   |-- config.py
|   |-- file_lock.py
|   |-- file_utils.py
|   |-- process_manager.py
|   |-- autostart.py
|   |-- tray_icon.py
|   `-- platform_utils.py
|-- cli/              # Command-line interface
|   |-- commands.py
|   |-- formatters.py
|   `-- banner.py
|-- trackly.py        # Main entry point
`-- trackly_daemon.py # Background daemon
```

- **backend/**: Tracking, persistence, process ownership, and platform integration
- **cli/**: User-facing components, uses Rich for formatting
- Keep modules focused and single-purpose

## Testing Guidelines

When adding new features:

1. Test on both Windows and Linux if possible
2. Test with Python 3.11, 3.12, and 3.13
3. Test edge cases and error conditions
4. Verify background process behavior
5. Check data integrity after operations

## Documentation

When changing functionality:

1. Update README.md if user-facing features change
2. Describe user-visible changes and compatibility requirements in the PR or release notes
3. Update docstrings in code
4. Add examples if introducing new commands
5. Update LINUX_GUIDE.md if Linux-specific

## Review Process

Pull requests will be reviewed for:

1. **Functionality**: Does it work as intended?
2. **Code Quality**: Is the code clean and maintainable?
3. **Security**: Does it introduce any vulnerabilities?
4. **Documentation**: Is it properly documented?
5. **Testing**: Has it been adequately tested?
6. **Compatibility**: Does it maintain cross-platform support?

## Priority Areas

Current areas where contributions are especially welcome:

1. **macOS Support**: Platform utilities for macOS window tracking
2. **Testing**: Unit tests and integration tests
3. **Documentation**: Tutorials, examples, use cases
4. **Performance**: Optimization improvements
5. **Features**: Productivity scoring, goal reminders, packaging
6. **UI**: Better CLI output and formatting

## Questions?

If you have questions about contributing:

1. Check existing issues and documentation
2. Create a GitHub issue with the "question" label
3. Be specific about what you're trying to accomplish

## License

By contributing to Trackly, you agree that your contributions will be licensed under the GNU General Public License v3.0.

---

Thank you for helping make Trackly better!
