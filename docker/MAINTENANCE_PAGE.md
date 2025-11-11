# Maintenance Page Feature
**Date**: 2025-11-11  
**Status**: ✅ ACTIVE

---

## 🚧 **What It Does**

When the Streamlit app is down or restarting, users see a beautiful maintenance page instead of a connection error.

---

## 🏗️ **Architecture**

```
User Browser
    ↓
http://localhost:8567
    ↓
┌─────────────────────┐
│  Nginx Proxy        │
│  (Always Running)   │
└─────────┬───────────┘
          │
          ├─→ App Running? → Forward to Streamlit ✅
          │
          └─→ App Down? → Show Maintenance Page 🚧
```

---

## 📁 **Files Created**

### **1. maintenance.html**
Beautiful maintenance page with:
- 🔧 Maintenance icon with pulse animation
- 📊 Current status indicator
- 🔄 Auto-retry every 10 seconds
- ⏰ Live timestamp
- 💡 Helpful information

### **2. nginx.conf**
Nginx configuration that:
- Proxies requests to Streamlit app
- Intercepts 502/503/504 errors
- Serves maintenance page when app is down
- Supports WebSocket for Streamlit
- Includes health check endpoint

### **3. docker-compose.yml** (Updated)
Now includes:
- **nginx service**: Reverse proxy (always running)
- **app service**: Streamlit app (may restart)

---

## 🎯 **How It Works**

### **Normal Operation** ✅
```
1. User visits http://localhost:8567
2. Nginx receives request
3. Nginx forwards to app:8567
4. Streamlit app responds
5. User sees chatbot interface
```

### **During Maintenance** 🚧
```
1. User visits http://localhost:8567
2. Nginx receives request
3. Nginx tries to connect to app:8567
4. App is down (502/503/504 error)
5. Nginx intercepts error
6. Nginx serves maintenance.html
7. User sees maintenance page
8. Page auto-retries every 10 seconds
```

---

## 🚀 **Deployment**

### **Start Services**:
```bash
cd docker
docker compose up --build
```

**What Happens**:
1. ✅ Nginx starts immediately (5s)
2. 🔄 App starts (40s)
3. 🚧 During startup: Maintenance page shows
4. ✅ After startup: App is accessible

### **Test Maintenance Page**:
```bash
# Stop the app container
docker stop property-chatbot-app

# Visit http://localhost:8567
# You'll see the maintenance page!

# Start the app again
docker start property-chatbot-app

# Page will auto-refresh and show the app
```

---

## 📊 **Benefits**

### **1. Better User Experience** ✅
- No confusing "Connection refused" errors
- Clear status information
- Auto-retry functionality
- Professional appearance

### **2. Continuous Availability** ✅
- Nginx stays running even when app restarts
- Port 8567 always responds
- Graceful degradation

### **3. Easy Maintenance** ✅
- Can update app without downtime
- Users know what's happening
- Auto-recovery when app is back

### **4. Offline Resilience** ✅
- Works even when connection is lost
- Nginx is lightweight and stable
- App can restart independently

---

## 🎨 **Maintenance Page Features**

### **Visual Elements**:
- 🔧 Animated wrench icon
- 💜 Purple gradient background
- ⚪ Clean white card design
- 🔄 Spinning loader
- 📱 Responsive design

### **Interactive Features**:
- ⏰ Live timestamp (updates every second)
- 🔄 Manual retry button
- ⚡ Auto-retry every 10 seconds
- 💡 Helpful status information

### **Information Displayed**:
- Current status
- What's happening
- Expected wait time
- Last check time

---

## 🔧 **Configuration**

### **Nginx Settings** (`nginx.conf`):
```nginx
# Upstream app
upstream streamlit_app {
    server app:8567 max_fails=3 fail_timeout=30s;
}

# Error pages
error_page 502 503 504 /maintenance.html;

# Proxy settings
proxy_intercept_errors on;  # Enable maintenance page
```

### **Docker Compose** (`docker-compose.yml`):
```yaml
nginx:
  image: nginx:alpine
  ports:
    - "8567:8567"
  volumes:
    - ./nginx.conf:/etc/nginx/nginx.conf:ro
    - ./maintenance.html:/usr/share/nginx/html/maintenance.html:ro
  depends_on:
    - app
  restart: unless-stopped

app:
  expose:
    - "8567"  # Not directly exposed, only via nginx
  restart: unless-stopped
```

---

## 🧪 **Testing Scenarios**

### **Scenario 1: Normal Startup**
```bash
docker compose up --build
```
**Expected**:
1. Nginx starts (5s) → Maintenance page
2. App starts (40s) → Maintenance page
3. App ready → Chatbot interface ✅

### **Scenario 2: App Crash**
```bash
# Simulate crash
docker stop property-chatbot-app
```
**Expected**:
1. App stops
2. Nginx detects failure
3. Maintenance page shows 🚧
4. App auto-restarts (restart: unless-stopped)
5. Chatbot interface returns ✅

### **Scenario 3: Manual Restart**
```bash
docker restart property-chatbot-app
```
**Expected**:
1. App restarts
2. Maintenance page shows during restart
3. Auto-retry detects app is back
4. Page refreshes to chatbot ✅

### **Scenario 4: Connection Lost**
```bash
# Disconnect internet
```
**Expected**:
1. Nginx keeps running ✅
2. App keeps running ✅
3. Both containers stay healthy
4. Can still test locally ✅

---

## 📝 **Customization**

### **Change Auto-Retry Interval**:
Edit `maintenance.html`:
```javascript
// Change from 10 seconds to 5 seconds
setTimeout(() => {
    location.reload();
}, 5000);  // Was 10000
```

### **Change Maintenance Message**:
Edit `maintenance.html`:
```html
<h1>Custom Message Here</h1>
<p>Your custom description...</p>
```

### **Change Colors**:
Edit `maintenance.html` CSS:
```css
background: linear-gradient(135deg, #YOUR_COLOR1 0%, #YOUR_COLOR2 100%);
```

---

## 🐛 **Troubleshooting**

### **Maintenance page not showing**:
```bash
# Check nginx logs
docker logs property-chatbot-nginx

# Verify nginx config
docker exec property-chatbot-nginx nginx -t

# Check if maintenance.html exists
docker exec property-chatbot-nginx ls /usr/share/nginx/html/
```

### **Nginx won't start**:
```bash
# Check syntax
nginx -t -c docker/nginx.conf

# View detailed logs
docker compose logs nginx
```

### **Page shows but doesn't auto-retry**:
- Check browser console for JavaScript errors
- Verify JavaScript is enabled
- Try manual refresh button

---

## ✅ **Summary**

**What Was Added**:
1. ✅ `maintenance.html` - Beautiful maintenance page
2. ✅ `nginx.conf` - Reverse proxy configuration
3. ✅ Updated `docker-compose.yml` - Added nginx service

**Benefits**:
- 🚧 Professional maintenance page
- ✅ Better user experience
- 🔄 Auto-retry functionality
- 💪 Continuous availability
- 🌐 Offline resilience

**Access**:
- **Normal**: http://localhost:8567 → Chatbot
- **Maintenance**: http://localhost:8567 → Maintenance page

**Status**: ✅ **PRODUCTION READY!**
