# MongoDB Atlas Vector Search Index Setup

## Overview

This application uses MongoDB Atlas Vector Search to find relevant clinical trials based on patient profiles. The vector search index **must be created manually** in the MongoDB Atlas UI before the application can perform vector searches.

## Why is this needed?

Vector search indexes in MongoDB Atlas cannot be created programmatically via the standard MongoDB drivers. They must be created through:
1. MongoDB Atlas UI (recommended)
2. MongoDB Atlas Admin API
3. Atlas CLI

## Step-by-Step Setup

### 1. Access MongoDB Atlas

1. Go to [MongoDB Atlas](https://cloud.mongodb.com)
2. Log in to your account
3. Select your project
4. Navigate to your cluster

### 2. Create Vector Search Index

1. Click on the **"Atlas Search"** tab (or **"Search"** in the left sidebar)
2. Click **"Create Search Index"**
3. Select **"JSON Editor"** (not Visual Editor)
4. Choose your database and collection:
   - **Database**: `demo_ctm` (or your configured `MONGODB_DB_NAME`)
   - **Collection**: `trials`

### 3. Index Configuration

Paste the following JSON configuration:

```json
{
  "name": "trial_criteria_vector_index",
  "type": "vectorSearch",
  "definition": {
    "fields": [
      {
        "type": "vector",
        "path": "embedding",
        "numDimensions": 1024,
        "similarity": "cosine"
      }
    ]
  }
}
```

### 4. Configuration Details

| Field | Value | Description |
|-------|-------|-------------|
| `name` | `trial_criteria_vector_index` | Must match `VECTOR_INDEX_NAME` in your `.env` |
| `type` | `vectorSearch` | Specifies this is a vector search index |
| `path` | `embedding` | Field name where embeddings are stored |
| `numDimensions` | `1024` | Dimension of voyage-4-large embeddings |
| `similarity` | `cosine` | Similarity metric (cosine, euclidean, or dotProduct) |

### 5. Create and Wait

1. Click **"Create Search Index"**
2. Wait for the index to build (typically 5-10 minutes)
3. Status will change from **"Building"** → **"Active"**

### 6. Verify Index Creation

Run the debug script to verify:

```bash
python debug_vector_search.py
```

Expected output:
```
✅ Vector search index exists
✅ Vector search working! Found X results
```

## Troubleshooting

### Index Not Found

**Symptom**: Vector search returns 0 results, debug script shows "Vector index exists: False"

**Solution**: 
1. Check that you created the index in the correct database and collection
2. Verify the index name matches exactly: `trial_criteria_vector_index`
3. Wait for index to finish building (check status in Atlas UI)

### Wrong Dimensions

**Symptom**: Error about dimension mismatch

**Solution**:
1. Verify you're using `voyage-4-large` model (1024 dimensions)
2. If using a different model, update `numDimensions` in the index definition
3. Delete and recreate the index with correct dimensions

### Index Building Forever

**Symptom**: Index stuck in "Building" status for > 30 minutes

**Solution**:
1. Check that your cluster has sufficient resources
2. Try deleting and recreating the index
3. Contact MongoDB Atlas support

## Alternative: Atlas Admin API

If you prefer programmatic creation, use the Atlas Admin API:

```bash
curl --request POST \
  --url "https://cloud.mongodb.com/api/atlas/v2/groups/{GROUP_ID}/clusters/{CLUSTER_NAME}/search/indexes" \
  --header "Content-Type: application/json" \
  --header "Accept: application/vnd.atlas.2023-01-01+json" \
  --digest --user "{PUBLIC_KEY}:{PRIVATE_KEY}" \
  --data '{
    "database": "demo_ctm",
    "collectionName": "trials",
    "name": "trial_criteria_vector_index",
    "type": "vectorSearch",
    "definition": {
      "fields": [
        {
          "type": "vector",
          "path": "embedding",
          "numDimensions": 1024,
          "similarity": "cosine"
        }
      ]
    }
  }'
```

Replace:
- `{GROUP_ID}`: Your Atlas project/group ID
- `{CLUSTER_NAME}`: Your cluster name
- `{PUBLIC_KEY}`: Your Atlas API public key
- `{PRIVATE_KEY}`: Your Atlas API private key

## Verification

After creating the index, verify it works:

```bash
# 1. Run debug script
python debug_vector_search.py

# 2. Run the demo
python run_demo.py
```

You should see trial matches being found and displayed.

## Summary

✅ **Required**: Vector search index must be created in Atlas UI  
✅ **Index Name**: `trial_criteria_vector_index`  
✅ **Collection**: `trials`  
✅ **Dimensions**: 1024 (for voyage-4-large)  
✅ **Similarity**: cosine  
✅ **Build Time**: 5-10 minutes  

Once the index is active, the application will automatically use it for vector search operations.

