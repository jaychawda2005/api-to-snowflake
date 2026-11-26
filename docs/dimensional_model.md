# Phase 6 — Dimensional Data Model

This document outlines the dimensional model designed for the DummyJSON e-commerce dataset.

## 1. Architecture Choice: Star Schema
We have chosen a **Star Schema** for the `ANALYTICS` (marts) layer. 
- **Why a Star Schema?** It is highly optimized for read-heavy analytical workloads. By denormalizing the descriptive attributes into wide dimension tables (`dim_product`, `dim_user`) and centralizing the measurable numeric events into a fact table (`fct_cart_items`), BI tools like Streamlit can easily and efficiently aggregate data without writing complex, deeply nested SQL joins.
- **Business Process**: The primary business process being measured is the **checkout/cart creation process**, capturing what users bought, how much they paid, and what discounts were applied.

## 2. Grain
The grain of the fact table is **one row per line item inside a cart**. 
Because a single cart contains multiple products, measuring at the cart level would hide product-specific metrics. Measuring at the line-item grain allows us to slice cart revenue by product category, brand, and user demographics simultaneously.

---

## 3. Dimensions

### `dim_product`
- **Purpose**: Describes the items being sold.
- **Grain**: One row per product.
- **Primary Key**: `product_id`
- **Business Meaning**: Allows slicing revenue and cart volume by category, brand, rating, and stock status.

| Column | Type | Description |
|--------|------|-------------|
| `product_id` | INT | Primary Key |
| `title` | VARCHAR | Product name |
| `description` | VARCHAR | Product description |
| `category` | VARCHAR | Product category (e.g., beauty, electronics) |
| `brand` | VARCHAR | Manufacturer brand |
| `sku` | VARCHAR | Stock Keeping Unit |
| `price` | FLOAT | Base MSRP price |
| `discount_percentage` | FLOAT | Default product discount |
| `rating` | FLOAT | Average customer rating |
| `stock` | INT | Current inventory levels |

### `dim_user`
- **Purpose**: Describes the customers creating the carts.
- **Grain**: One row per user.
- **Primary Key**: `user_id`
- **Business Meaning**: Allows slicing cart metrics by user demographics (age, gender), physical location (state, country), and corporate affiliation (company department).

| Column | Type | Description |
|--------|------|-------------|
| `user_id` | INT | Primary Key |
| `full_name` | VARCHAR | First and last name combined |
| `age` | INT | User's age |
| `gender` | VARCHAR | User's gender |
| `email` | VARCHAR | Contact email |
| `address_city` | VARCHAR | User's city |
| `address_state` | VARCHAR | User's state |
| `address_country` | VARCHAR | User's country |
| `company_department` | VARCHAR | Department user works in |
| `role` | VARCHAR | System role (e.g., admin, user) |

---

## 4. Fact Table

### `fct_cart_items`
- **Purpose**: Captures the quantitative measures of the cart creation business process.
- **Grain**: One row per product line item within a cart.
- **Primary Key**: `cart_item_key` (Surrogate key generated via hash of `cart_id` and `product_id`).
- **Foreign Keys**: `product_id` (joins to `dim_product`), `user_id` (joins to `dim_user`).

| Column | Type | Description |
|--------|------|-------------|
| `cart_item_key` | VARCHAR | Primary Key (Surrogate Hash) |
| `cart_id` | INT | Degenerate dimension (parent cart) |
| `product_id` | INT | Foreign Key -> `dim_product` |
| `user_id` | INT | Foreign Key -> `dim_user` |
| `unit_price` | FLOAT | Price of the product at time of cart |
| `quantity` | INT | Number of units added to cart |
| `line_total` | FLOAT | `unit_price` * `quantity` (before discount) |
| `discount_percentage` | FLOAT | Discount applied to this line item |
| `discounted_line_total` | FLOAT | Final price after discount |
| `cart_total_products` | INT | Total unique products in the parent cart |
| `cart_total_quantity` | INT | Total units across all products in parent cart |

---

## 5. Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    fct_cart_items {
        varchar cart_item_key PK
        int cart_id
        int user_id FK
        int product_id FK
        float unit_price
        int quantity
        float line_total
        float discount_percentage
        float discounted_line_total
    }
    
    dim_product {
        int product_id PK
        varchar title
        varchar category
        varchar brand
        float price
        float rating
    }
    
    dim_user {
        int user_id PK
        varchar full_name
        int age
        varchar gender
        varchar address_city
        varchar address_state
    }

    fct_cart_items }o--|| dim_product : "contains"
    fct_cart_items }o--|| dim_user : "created_by"
```
