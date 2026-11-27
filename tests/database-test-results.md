Qdrant Database Testing

Tested by: Dre
Setup: Local MacBook using Docker exe that i downloaded
AI tool used: ChatGPT

AI Testing Instructions

Chat was used to help in developing commands for testing the database connectivity, vector storage, vector search, and container readiness.

Test Results

Test

Expected result

Actual result

Status

Container startup

Container starts successfully

Container running

PASS

Database connectivity

Successful API response

Qdrant version 1.12.6 returned

PASS

Database readiness

HTTP 200

All shards are ready

PASS

Collection creation

Collection created

test_collection created

PASS

Vector insertion

Vector stored

Operation completed

PASS

Vector retrieval

Document returned

Correct document returned

PASS

Vector search

Similarity score of 1.0

Score of 1.0 returned

PASS

Data persistence

Data survives container recreation

Document still available

PASS

Health check

Container reports healthy

Container healthy

PASS

Conclusion

All initial database tests passed. Qdrant successfully stored, retrieved, and searched vectors. The database also retained its data after the container was removed and recreated.

I will do more testing once i send this over to the GCP.
