# Docker Setup - Simple & Easy

Quick Docker setup for the Property Search Chatbot.

---

## 🚀 **Quick Start**

### **1. Setup Environment**

```bash
cd docker

# Copy environment template
cp .env.example .env

# Edit with your AWS credentials
notepad .env  # Windows
nano .env     # Linux/Mac
```

Add your AWS credentials:
```env
AWS_ACCESS_KEY_ID=AKIAXXXXXXXXXXXXXXXX
AWS_SECRET_ACCESS_KEY=xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
AWS_DEFAULT_REGION=ap-southeast-1
```

### **2. Build and Run**

```bash
# Build the image
docker-compose build

# Start the application
docker-compose up -d

# View logs
docker-compose logs -f
```

### **3. Access Application**

Open browser: **http://localhost:8501**

---

## 📋 **Prerequisites**

- Docker Desktop installed
- AWS credentials (for Bedrock and Secrets Manager)
- Your database already set up (with data)
- 4GB RAM available

---

## 🔧 **Common Commands**

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Restart
docker-compose restart

# View logs
docker-compose logs -f

# Access shell
docker-compose exec app bash

# Rebuild after code changes
docker-compose build --no-cache
docker-compose up -d
```

---

## 🗃️ **What's Included**

```
docker/
├── Dockerfile              # Simple container definition
├── docker-compose.yml      # Service configuration
├── .env.example           # Environment template
├── .dockerignore          # Files to exclude
└── README.md              # This file
```

---

## 🔄 **Updates and Maintenance**

### **Update Application**
```bash
# Pull latest code
git pull origin main

# Rebuild and restart
docker-compose build --no-cache app
docker-compose up -d app
```

### **Update Dependencies**
```bash
# Edit requirements.txt
# Then rebuild
docker-compose build --no-cache app
```

### **Clean Up**
```bash
# Remove stopped containers
docker-compose rm -f

# Remove unused images
docker image prune -a

# Remove volumes (WARNING: deletes data!)
docker-compose down -v
```

---

## 📞 **Support**

### **Logs Location**
- **Application:** `docker-compose logs app`
- **Database:** `docker-compose logs postgres`

### **Common Issues**
- See troubleshooting section above
- Check application logs for detailed errors
- Verify AWS credentials and Secrets Manager access

---

## ✅ **Verification Checklist**

- [ ] Docker and Docker Compose installed
- [ ] AWS credentials configured
- [ ] `.env` file created with correct values
- [ ] Port 8501 available
- [ ] At least 4GB RAM available
- [ ] Internet connection for downloading models
- [ ] PostgreSQL port 5432 not in use

---

## 🎯 **Quick Test**

After starting the containers:

```bash
# 1. Check services are running
docker-compose ps

# 2. Check health
curl http://localhost:8501/_stcore/health

# 3. Check logs for errors
docker-compose logs app | grep ERROR

# 4. Access UI
# Open: http://localhost:8501
# Try query: "hdbs in yishun"
```

---

**Deployment Time:** ~5 minutes  
**First Run (model download):** ~10 minutes  
**Subsequent Runs:** ~30 seconds

**🎉 You're all set! Happy deploying!**
