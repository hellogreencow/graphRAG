# Contributing to GraphRAG

Thank you for your interest in contributing to GraphRAG! We welcome contributions from the community.

## 🚀 Quick Start

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/graphrag.git
   cd graphrag
   ```

2. **Set up development environment**
   ```bash
   # Install Python dependencies
   pip install -e ".[dev]"

   # Install pre-commit hooks
   pre-commit install
   ```

3. **Run tests**
   ```bash
   pytest
   ```

## 📋 Development Guidelines

### Code Style

- Follow [PEP 8](https://pep8.org/) style guidelines
- Use type hints for all function parameters and return values
- Write descriptive commit messages
- Keep functions focused and modular

### Testing

- Write tests for all new features
- Maintain test coverage above 80%
- Run the full test suite before submitting PRs:
  ```bash
  pytest --cov=graphrag --cov-report=html
  ```

### Documentation

- Update docstrings for all public functions
- Add examples for complex features
- Update the README if you add new functionality

## 🛠️ Development Workflow

### 1. Choose an Issue

- Check the [Issues](https://github.com/yourusername/graphrag/issues) page
- Look for issues labeled `good first issue` or `help wanted`
- Comment on the issue to indicate you're working on it

### 2. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/issue-number-description
```

### 3. Make Changes

- Follow the existing code patterns
- Add tests for your changes
- Update documentation as needed
- Ensure all tests pass

### 4. Commit Changes

```bash
git add .
git commit -m "feat: add new feature description

- What was changed
- Why it was changed
- How it was implemented"
```

### 5. Create Pull Request

- Push your branch to GitHub
- Create a pull request with a clear description
- Reference any related issues
- Request review from maintainers

## 🧪 Testing

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_specific.py

# Run with coverage
pytest --cov=graphrag

# Run only fast tests
pytest -m "not slow"
```

### Writing Tests

- Place test files in the `tests/` directory
- Name test files as `test_*.py`
- Use descriptive test function names: `test_should_do_something`
- Include docstrings explaining what each test validates

Example test structure:
```python
import pytest
from graphrag import SomeClass


class TestSomeClass:
    def test_initialization(self):
        """Test that SomeClass initializes correctly."""
        obj = SomeClass(param="value")
        assert obj.param == "value"

    def test_some_method(self):
        """Test that some_method works as expected."""
        obj = SomeClass()
        result = obj.some_method()
        assert result is not None
```

## 📚 Documentation

### Code Documentation

- Use Google-style docstrings
- Document all parameters, return values, and exceptions
- Include examples for complex functions

```python
def process_data(data: dict, config: Config) -> ProcessedData:
    """Process raw data according to configuration.

    Args:
        data: Raw data dictionary to process
        config: Configuration object with processing parameters

    Returns:
        ProcessedData object with cleaned and transformed data

    Raises:
        ValueError: If data format is invalid
        ConfigError: If configuration is malformed

    Example:
        >>> config = Config(threshold=0.5)
        >>> data = {"values": [1, 2, 3]}
        >>> result = process_data(data, config)
        >>> result.mean > 0
        True
    """
```

### Updating Documentation

- Update README.md for new features
- Add examples to the `examples/` directory
- Update docstrings for any API changes

## 🔧 Development Tools

### Pre-commit Hooks

We use pre-commit hooks to maintain code quality:

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

### Code Quality Tools

- **Black**: Code formatting
- **isort**: Import sorting
- **ruff**: Fast Python linter
- **mypy**: Static type checking

```bash
# Format code
black src/ tests/

# Sort imports
isort src/ tests/

# Lint code
ruff check src/ tests/

# Type check
mypy src/
```

## 🐛 Reporting Issues

- Use the [Issues](https://github.com/yourusername/graphrag/issues) page
- Provide clear reproduction steps
- Include error messages and stack traces
- Specify your environment (Python version, OS, etc.)

## 💡 Feature Requests

- Start a [Discussion](https://github.com/yourusername/graphrag/discussions) for new ideas
- Clearly describe the problem you're trying to solve
- Include examples of how you'd like to use the feature

## 📜 Code of Conduct

- Be respectful and inclusive
- Focus on constructive feedback
- Help create a positive community

## 🎉 Recognition

Contributors will be:
- Listed in CHANGELOG.md
- Recognized in release notes
- Added to a future contributors file

Thank you for contributing to GraphRAG! 🚀
