# StatW Free Deployment Guide

This guide will help you deploy StatW using free hosting services: Railway for the backend and Vercel for the frontend.

## 🚀 Quick Start

### Prerequisites
- GitHub account
- Railway account (free tier)
- Vercel account (free tier)

## 📋 Step 1: Prepare Your Repository

1. **Push your code to GitHub** (if not already done):
   ```bash
   git add .
   git commit -m "Prepare for deployment"
   git push origin main
   ```

## 🚂 Step 2: Deploy Backend on Railway

### 2.1 Create Railway Project
1. Go to [Railway.app](https://railway.app)
2. Sign up/Login with GitHub
3. Click "New Project"
4. Select "Deploy from GitHub repo"
5. Choose your StatW repository

### 2.2 Configure Services
Railway will automatically detect your project. You need to add:

1. **PostgreSQL Database**:
   - Click "Add Service" → "Database" → "PostgreSQL"
   - Railway will automatically set `DATABASE_URL`

2. **Redis Cache**:
   - Click "Add Service" → "Database" → "Redis"
   - Railway will automatically set `REDIS_URL`

### 2.3 Set Environment Variables
In your Railway project settings, add these environment variables:

```env
# Application Settings
APP_NAME=StatW API
APP_VERSION=1.0.0
DEBUG=false
API_V1_PREFIX=/api/v1

# Security (CRITICAL - Use the generated key)
SECRET_KEY=bDcpq00Q-NsDmKPnvHpCIqjwZr4loAqdVOwczafkmDQ
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7

# Cache TTL Settings (seconds)
CACHE_TTL_PLAYERS=3600
CACHE_TTL_TEAMS=7200
CACHE_TTL_GAMES=1800
CACHE_TTL_STATS=900
CACHE_TTL_FANTASY=600

# Rate Limiting (requests per minute)
RATE_LIMIT_FREE=60
RATE_LIMIT_PREMIUM=300
RATE_LIMIT_ADMIN=1000

# CORS Origins (Update after frontend deployment)
CORS_ORIGINS=["https://your-frontend-domain.vercel.app"]

# Pagination
DEFAULT_PAGE_SIZE=20
MAX_PAGE_SIZE=100

# Logging
LOG_LEVEL=INFO

# Railway specific
PORT=8000
```

### 2.4 Deploy
1. Railway will automatically deploy when you push to GitHub
2. Wait for deployment to complete
3. Note your Railway backend URL (e.g., `https://your-app.railway.app`)

### 2.5 Run Database Migrations
1. In Railway dashboard, go to your project
2. Open the "Deploy" tab
3. Click on "Variables" and add:
   ```
   RAILWAY_RUN_COMMAND=alembic upgrade head
   ```
4. Or use Railway CLI:
   ```bash
   railway run alembic upgrade head
   ```

## ▲ Step 3: Deploy Frontend on Vercel

### 3.1 Create Vercel Project
1. Go to [Vercel.com](https://vercel.com)
2. Sign up/Login with GitHub
3. Click "New Project"
4. Import your StatW repository
5. Set root directory to `frontend`

### 3.2 Configure Build Settings
Vercel should auto-detect Next.js. Verify these settings:
- **Framework Preset**: Next.js
- **Root Directory**: `frontend`
- **Build Command**: `npm run build`
- **Output Directory**: `.next`

### 3.3 Set Environment Variables
In Vercel project settings → Environment Variables, add:

```env
# API Configuration (Replace with your Railway URL)
NEXT_PUBLIC_API_URL=https://your-railway-backend.railway.app

# Environment
NODE_ENV=production
```

### 3.4 Deploy
1. Click "Deploy"
2. Wait for deployment to complete
3. Note your Vercel frontend URL (e.g., `https://your-app.vercel.app`)

## 🔄 Step 4: Update CORS Settings

1. Go back to Railway
2. Update the `CORS_ORIGINS` environment variable:
   ```env
   CORS_ORIGINS=["https://your-app.vercel.app", "https://statw.vercel.app"]
   ```
3. Redeploy the backend

## ✅ Step 5: Verify Deployment

### Backend Health Check
Visit: `https://your-railway-backend.railway.app/health`

Expected response:
```json
{
  "status": "healthy",
  "version": "1.0.0"
}
```

### Frontend Check
Visit: `https://your-app.vercel.app`

The app should load and be able to connect to the backend.

### API Documentation
Visit: `https://your-railway-backend.railway.app/api/docs`

## 📊 Free Tier Limitations

### Railway Free Tier
- **Execution Time**: 500 hours/month
- **Memory**: 512MB RAM
- **Storage**: 1GB
- **Bandwidth**: 100GB/month
- **Databases**: PostgreSQL + Redis included

### Vercel Free Tier
- **Bandwidth**: 100GB/month
- **Serverless Function Executions**: 100GB-hours/month
- **Build Time**: 6,000 minutes/month
- **Custom Domains**: Unlimited

## 🔧 Troubleshooting

### Common Issues

1. **Database Connection Error**:
   - Ensure PostgreSQL service is running in Railway
   - Check `DATABASE_URL` is set correctly

2. **Redis Connection Error**:
   - Ensure Redis service is running in Railway
   - Check `REDIS_URL` is set correctly

3. **CORS Errors**:
   - Update `CORS_ORIGINS` with your Vercel domain
   - Redeploy backend after changes

4. **Build Failures**:
   - Check build logs in Railway/Vercel dashboards
   - Ensure all dependencies are in `requirements.txt`/`package.json`

### Monitoring

1. **Railway Logs**:
   - Go to Railway dashboard → Your project → Deployments
   - Click on latest deployment to view logs

2. **Vercel Logs**:
   - Go to Vercel dashboard → Your project → Functions
   - View real-time logs and errors

## 🚀 Next Steps

1. **Custom Domain** (Optional):
   - Add custom domain in Vercel settings
   - Update CORS settings accordingly

2. **SSL Certificate**:
   - Both Railway and Vercel provide SSL automatically

3. **Monitoring**:
   - Set up error tracking (Sentry)
   - Monitor performance and usage

4. **Scaling**:
   - Monitor free tier usage
   - Upgrade to paid plans when needed

## 💰 Cost Breakdown

| Service | Free Tier | Paid Tier (if needed) |
|---------|-----------|----------------------|
| Railway | $0/month (500 hours) | $5/month (unlimited) |
| Vercel | $0/month (hobby) | $20/month (pro) |
| **Total** | **$0/month** | **$25/month** |

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review Railway/Vercel documentation
3. Check GitHub Issues for similar problems

---

**🎉 Congratulations!** Your StatW application is now deployed and running on free hosting services!