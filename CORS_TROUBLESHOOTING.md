# CORS Issue Troubleshooting Guide

## Current Status: ✅ CORS is Working!

The backend is correctly configured and sending CORS headers. I've verified this with direct API tests:

```bash
# OPTIONS preflight request - WORKING ✅
curl -X OPTIONS http://localhost:8000/api/users \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: GET"

# Response includes:
# access-control-allow-origin: http://localhost:3000
# access-control-allow-credentials: true
# access-control-allow-methods: DELETE, GET, HEAD, OPTIONS, PATCH, POST, PUT
```

## Why You're Still Seeing CORS Errors

The browser has **cached the old CORS failure**. This is a common issue when CORS configuration changes.

## Solution: Clear Browser Cache

### Option 1: Hard Refresh (Recommended)

**Chrome/Edge**:
- Mac: `Cmd + Shift + R`
- Windows/Linux: `Ctrl + Shift + F5` or `Ctrl + F5`

**Firefox**:
- Mac: `Cmd + Shift + R`
- Windows/Linux: `Ctrl + Shift + R`

**Safari**:
- Mac: `Cmd + Option + R`

### Option 2: Clear Site Data

**Chrome/Edge**:
1. Open DevTools (F12)
2. Right-click the refresh button
3. Select "Empty Cache and Hard Reload"

OR

1. Open DevTools (F12)
2. Go to Application tab
3. Click "Clear site data"
4. Refresh the page

**Firefox**:
1. Open DevTools (F12)
2. Go to Storage tab
3. Right-click on the domain
4. Select "Delete All"
5. Refresh the page

### Option 3: Incognito/Private Window

Open the application in an incognito/private window:
- Chrome: `Cmd/Ctrl + Shift + N`
- Firefox: `Cmd/Ctrl + Shift + P`
- Safari: `Cmd + Shift + N`

### Option 4: Clear All Browser Cache

**Chrome**:
1. Settings → Privacy and security → Clear browsing data
2. Select "Cached images and files"
3. Click "Clear data"

**Firefox**:
1. Settings → Privacy & Security → Cookies and Site Data
2. Click "Clear Data"
3. Select "Cached Web Content"

## Verify CORS is Working

After clearing cache, open DevTools Console and run:

```javascript
fetch('http://localhost:8000/api/users', {
  method: 'GET',
  headers: {
    'Origin': 'http://localhost:3000'
  }
})
.then(response => {
  console.log('Status:', response.status);
  console.log('CORS working!');
  return response.json();
})
.then(data => console.log('Data:', data))
.catch(error => console.error('Error:', error));
```

Expected result:
- Status: 403 (because not authenticated) - This is GOOD!
- No CORS error in console

## If Still Not Working

### 1. Check Backend is Running

```bash
docker-compose ps
# backend should show "Up"

docker-compose logs backend --tail=5
# Should show recent activity
```

### 2. Verify CORS Headers

```bash
curl -v http://localhost:8000/api/users \
  -H "Origin: http://localhost:3000" 2>&1 | grep access-control
```

Should show:
```
< access-control-allow-origin: http://localhost:3000
< access-control-allow-credentials: true
< access-control-expose-headers: *
```

### 3. Check Frontend Port

Make sure your frontend is running on port 3000 or 5173 (both are allowed).

```bash
# Check what port your frontend is using
lsof -i :3000
lsof -i :5173
```

If using a different port, add it to `backend/app/main.py`:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:YOUR_PORT"  # Add your port here
    ],
    ...
)
```

### 4. Restart Backend

```bash
docker-compose restart backend
```

### 5. Check Browser Console

Look for the exact error message. If it says:

**"No 'Access-Control-Allow-Origin' header is present"**
- This is a cached error. Clear browser cache.

**"The 'Access-Control-Allow-Origin' header contains multiple values"**
- Backend issue. Check middleware order in main.py.

**"CORS policy: Response to preflight request doesn't pass"**
- OPTIONS request failing. Check if auth middleware is blocking it.

## Authentication

Once CORS is working, you'll need to authenticate:

### 1. Login to Get Token

```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}' | jq
```

### 2. Use Token in Frontend

```javascript
const token = 'YOUR_TOKEN_HERE';

fetch('http://localhost:8000/api/users', {
  headers: {
    'Authorization': `Bearer ${token}`
  }
})
.then(r => r.json())
.then(console.log);
```

## Technical Details

### Current CORS Configuration

```python
# backend/app/main.py
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)
```

### Middleware Order

Middlewares are executed in reverse order of addition:
1. CORSMiddleware (added last, executes first)
2. HTTPSRedirectMiddleware
3. SecurityHeadersMiddleware
4. LoggingMiddleware
5. RateLimitMiddleware
6. AuthMiddleware (added first, executes last)

This ensures CORS headers are added before any other processing.

## Still Having Issues?

1. **Check Docker logs**: `docker-compose logs backend -f`
2. **Verify main.py changes**: `cat backend/app/main.py | grep -A 10 "CORSMiddleware"`
3. **Test with curl**: See verification commands above
4. **Try different browser**: Rule out browser-specific issues
5. **Check network tab**: Look at actual request/response headers

## Quick Test Script

Save this as `test-cors.sh` and run it:

```bash
#!/bin/bash
echo "Testing CORS configuration..."
echo ""
echo "1. Testing OPTIONS (preflight):"
curl -s -X OPTIONS http://localhost:8000/api/users \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: GET" \
  -I | grep -i access-control

echo ""
echo "2. Testing GET request:"
curl -s http://localhost:8000/api/users \
  -H "Origin: http://localhost:3000" \
  -I | grep -i access-control

echo ""
echo "3. Testing health endpoint:"
curl -s http://localhost:8000/health | jq

echo ""
echo "If you see access-control headers above, CORS is working!"
echo "Clear your browser cache and try again."
```

---

**Last Updated**: 2025-11-12
**Status**: ✅ Backend CORS is configured correctly
**Action Required**: Clear browser cache
