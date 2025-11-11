# Quick Test - Maintenance Page
**Date**: 2025-11-11

---

## 🧪 **Step 1: Test Maintenance Page Only**

This will verify the maintenance page works before adding complexity.

### **Run Test**:
```bash
cd docker
docker compose -f docker-compose-test.yml up
```

### **Expected**:
- ✅ Nginx starts in 2 seconds
- ✅ Visit http://localhost:8567
- ✅ See beautiful maintenance page!

### **If This Works**:
The maintenance page HTML is fine, and we can proceed to full setup.

### **If This Doesn't Work**:
There's an issue with Docker/port binding.

---

## 🚀 **Step 2: Full Setup (After Test Passes)**

```bash
# Stop test
docker compose -f docker-compose-test.yml down

# Start full system
docker compose up --build
```

---

## 🔍 **Debugging Commands**

### **Check if nginx is running**:
```bash
docker ps
# Should see: property-chatbot-nginx-test
```

### **Check nginx logs**:
```bash
docker logs property-chatbot-nginx-test
```

### **Check if port is listening**:
```bash
netstat -an | findstr 8567
# Should see: TCP 0.0.0.0:8567 LISTENING
```

### **Test from inside container**:
```bash
docker exec property-chatbot-nginx-test wget -O- http://localhost:80
# Should see HTML content
```

---

## ✅ **Expected Output**

When you visit http://localhost:8567, you should see:

```
🔧 System Maintenance

The Property Search chatbot is currently 
undergoing maintenance and will be back 
online shortly.

[Spinning loader]
[Retry button]
```

---

## 🐛 **Common Issues**

### **Issue 1: Port already in use**
```bash
# Find what's using port 8567
netstat -ano | findstr 8567

# Kill the process (replace PID)
taskkill /PID <PID> /F
```

### **Issue 2: Docker not running**
```bash
# Check Docker Desktop is running
docker ps
```

### **Issue 3: Firewall blocking**
- Check Windows Firewall
- Allow Docker Desktop
- Allow port 8567

---

## 📝 **Next Steps**

1. ✅ Run test: `docker compose -f docker-compose-test.yml up`
2. ✅ Visit: http://localhost:8567
3. ✅ Verify maintenance page shows
4. ✅ If works, proceed to full setup
5. ✅ If doesn't work, check debugging commands above

**Let's test this first!**
