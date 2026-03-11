# Python 3.14 Compatibility Notes

This project is compatible with Python 3.14. The requirements.txt has been updated to use flexible version constraints that work with the latest Python version.

## Key Changes for Python 3.14

### 1. Removed voyageai SDK
- **Reason**: We now use direct HTTP requests to MongoDB AI endpoint
- **Benefit**: Better compatibility and no dependency on SDK updates
- **Implementation**: Using `httpx` for async HTTP requests

### 2. Updated pandas Version
- **Old**: `pandas==2.1.4` (not compatible with Python 3.14)
- **New**: `pandas>=2.2.0` (compatible with Python 3.14)

### 3. Flexible Version Constraints
All packages now use `>=` instead of `==` to allow pip to resolve the best compatible versions for Python 3.14.

## Installation

```bash
# Create virtual environment
python3.14 -m venv venv

# Activate virtual environment
source venv/bin/activate  # On macOS/Linux
# or
venv\Scripts\activate  # On Windows

# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt
```

## Verification

After installation, verify everything works:

```bash
python quick_test.py
```

This will test:
- ✓ All imports
- ✓ Environment variables
- ✓ MongoDB connection
- ✓ Grove AI (HTTP requests)
- ✓ MongoDB AI (HTTP requests)

## Troubleshooting

### If you encounter build errors:

1. **Update build tools**:
   ```bash
   pip install --upgrade pip setuptools wheel
   ```

2. **Install specific packages first**:
   ```bash
   pip install numpy pandas
   pip install -r requirements.txt
   ```

3. **Use pre-built wheels** (if available):
   ```bash
   pip install --only-binary :all: -r requirements.txt
   ```

### If specific packages fail:

Some packages may not have pre-built wheels for Python 3.14 yet. In that case:

1. **Check for updates**:
   ```bash
   pip install --upgrade <package-name>
   ```

2. **Install build dependencies** (macOS):
   ```bash
   brew install pkg-config
   ```

3. **Use Python 3.12 or 3.13** (recommended for production):
   ```bash
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

## HTTP-Based Architecture Benefits

The migration to HTTP requests (instead of SDKs) provides:

✅ **Better Python 3.14 compatibility** - No dependency on SDK updates  
✅ **Full control** - Direct HTTP requests with custom headers  
✅ **Transparency** - See exactly what's being sent/received  
✅ **Easier debugging** - HTTP logs show all API interactions  

## Recommended Python Version

While this project works with Python 3.14, we recommend:

- **Development**: Python 3.12 or 3.13 (best package support)
- **Production**: Python 3.12 LTS (most stable)
- **Testing**: Python 3.14 (latest features)

## Package Notes

### Core Dependencies (Python 3.14 Compatible)
- ✅ `fastapi` - Full support
- ✅ `httpx` - Full support
- ✅ `pydantic` - Full support
- ✅ `pymongo` - Full support
- ✅ `langchain-*` - Full support
- ✅ `numpy` - Full support (latest versions)
- ✅ `pandas` - Full support (2.2.0+)

### Removed Dependencies
- ❌ `voyageai` - Replaced with HTTP requests

## Support

If you encounter any Python 3.14 specific issues:

1. Check the error message for missing build dependencies
2. Try installing packages individually to isolate the issue
3. Consider using Python 3.12 or 3.13 for production deployments
4. Report issues with specific package versions

## Summary

The project is **fully compatible with Python 3.14** thanks to:
- HTTP-based API calls (no SDK dependencies for embeddings)
- Flexible version constraints
- Updated pandas version
- Modern async architecture with httpx

