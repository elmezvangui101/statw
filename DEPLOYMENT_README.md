# 🚀 StatW Deployment Files

This directory contains all the necessary files for deploying StatW to free hosting services.

## 📁 Deployment Files Overview

### Backend (Railway) Files
- **`railway.json`** - Railway deployment configuration
- **`Procfile`** - Process definitions for Railway
- **`.env.production`** - Production environment variables template
- **`requirements.txt`** - Python dependencies (already existed)

### Frontend (Vercel) Files
- **`frontend/vercel.json`** - Vercel deployment configuration
- **`frontend/.env.production`** - Frontend production environment variables

### Helper Files
- **`deploy.py`** - Deployment preparation script
- **`DEPLOYMENT_GUIDE.md`** - Comprehensive deployment instructions
- **`DEPLOYMENT_README.md`** - This file

## 🎯 Quick Start

1. **Run the deployment helper**:
   ```bash
   python deploy.py
   ```

2. **Follow the checklist** printed by the script

3. **Read the detailed guide**: `DEPLOYMENT_GUIDE.md`

## 🔑 Important Notes

### Security
- **SECRET_KEY**: A secure key has been generated for you
- **Environment Variables**: Never commit production secrets to git
- **CORS**: Update CORS_ORIGINS with your actual frontend domain

### Free Tier Limits
- **Railway**: 500 hours/month, 512MB RAM, 1GB storage
- **Vercel**: 100GB bandwidth/month, unlimited builds

### Required Accounts
- GitHub account (for code repository)
- Railway account (backend hosting)
- Vercel account (frontend hosting)

## 🆘 Need Help?

1. Check `DEPLOYMENT_GUIDE.md` for detailed instructions
2. Review the troubleshooting section in the guide
3. Verify all environment variables are set correctly

## 📊 Deployment Architecture

```
GitHub Repository
├── Backend Code → Railway (PostgreSQL + Redis)
└── Frontend Code → Vercel (Static + Serverless)
```

**Total Cost**: $0/month (within free tiers)

---

**Ready to deploy?** Run `python deploy.py` and follow the checklist! 🚀