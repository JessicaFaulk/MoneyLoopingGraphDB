# Real-Time Fraud Detection with Neo4j

### **The Problem: The "Join Pain" in Relational Databases**
Detecting circular money transfers (money laundering) in a traditional SQL database requires multiple self-joins on a transaction table. As the "depth" of the search increases (e.g., searching for a 5-step loop), the computational cost grows exponentially ($O(n^k)$), leading to slow queries and system timeouts.

### **The Solution: Native Graph Traversal**
This project demonstrates how **Neo4j** solves this problem using "Index-free Adjacency." Instead of joining tables, the engine follows physical memory pointers between nodes. This allows for constant-time relationship traversal, enabling the detection of complex fraud rings in milliseconds, regardless of the total dataset size.

---

## Quick Start
This project is fully containerized for easy review. Be sure to run these commands within the containing folder (aka be sure to change directory first)

1.  **Start the Database:**
    ```bash
    docker-compose up -d
    ```
2.  **Seed the Data:**
    ```bash
    python seed.py
    ```
3.  **Run Fraud Detection:**
    ```bash
    python detect.py
    ```

---

## Architecture & Tech Stack
* **Database:** Neo4j 5.x (Graph Database)
* **Language:** Python 3.9+
* **Infrastructure:** Docker & Docker Compose
* **Data Generation:** `Faker` library for realistic synthetic banking data.

---

## Fraud Patterns Detected

### **1. Circular Money Laundering (The Loop)**
**Query Pattern:** `(Account A) -> (Account B) -> (Account C) -> (Account A)`
In this project, we use a recursive Cypher query to identify money that returns to its origin within 3-5 hops.

```neo4j
MATCH path = (a:Account)-[:TRANSFERRED*3..5]->(a)
MATCH (p:Person)-[:OWNS]->(a)
WITH path, a, p, relationships(path) AS transfers
RETURN 
    p.name AS suspect_name,
    a.id AS focal_account,
    [n in nodes(path) | n.id] AS full_transfer_path,
    size(transfers) AS number_of_transfers,
    reduce(s = 0, t in transfers | s + t.amount) AS total_laundered_volume
ORDER BY total_laundered_volume DESC
````

**Detection Logic:** Identifies accounts that pass money through a chain of 3 to 5 intermediaries before returning it to the original sender.

![Circular Fraud Loop](./MoneyLoop/fraud_graph.png)

### **2. Synthetic Identity Clusters**
**Query Pattern:** Multiple `Person` nodes sharing a single `PhoneNumber` or `Address`. 

A classic red flag for automated account creation is multiple similar but slightly different name but sharing identical contact information.


```neo4j
MATCH (ph:PhoneNumber)<-[:HAS_PHONE]-(p:Person)
WITH ph, collect(p.name) AS names, count(p) AS count
WHERE count > 1
RETURN 
    ph.number AS shared_phone,
    names,
    count AS collision_count
ORDER BY collision_count DESC
````
**Detection Logic:** Identifies accounts that share the same phone number as other accounts.

![Identity Clustering](./MoneyLoop/identity_resolution.png)

---

## Performance Insight
| Feature | Relational (SQL) | Graph (Neo4j) |
| :--- | :--- | :--- |
| **Complexity** | Exponential ($O(n^k)$) | Linear ($O(depth)$) |
| **Storage** | Normalized Tables | Nodes & Relationships |
| **Relationship Lookup** | Index Lookups + Joins | Direct Pointer Traversal |

---

## Folder Structure
* `seed.py`: Connects to Neo4j and injects 50 honest users and 1 hidden fraud ring.
* `detect.py`: Executes the Cypher "Detection" query and alerts the user.
* `docker-compose.yml`: Provisions the Neo4j instance with the APOC plugin pre-configured.

---

## Some Takeaways
* **ACID Compliance:** Implemented transaction functions in the Neo4j Python driver to ensure data integrity during the seeding process.
* **Graph Modeling:** Learned to treat "relationships" as first-class citizens rather than foreign key constraints.