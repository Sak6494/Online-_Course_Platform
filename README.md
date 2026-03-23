# Online-_Course_Platform
# Online Course System API

A fully-featured **Online Course System API** built with **FastAPI**.  
Manage courses, enrollments, and student wishlists with support for search, filters, sorting, pagination, and gift enrollments.

---

## Table of Contents
1. [Features](#features)
2. [Installation](#installation)
3. [Running the API](#running-the-api)
4. [API Endpoints](#api-endpoints)
5. [Example Usage](#example-usage)
6. [Dependencies](#dependencies)
7. [Notes](#notes)

---

## Features

### Courses
- List all courses and get summary stats
- Search, filter, sort, and paginate courses
- Add, update, and delete courses (cannot delete if students are enrolled)
- Browse courses combining keyword, category, level, price, sorting, and pagination

### Enrollments
- Enroll students in courses with optional coupon codes (`STUDENT20`, `FLAT500`) and gift enrollments
- View all enrollments with metadata
- Search, sort, and paginate enrollments

### Wishlist
- Add/remove courses from a student's wishlist
- View wishlist and total value
- Enroll all wishlist courses at once
