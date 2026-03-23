from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, EmailStr

app = FastAPI()

@app.get('/')
def home():
    return {"message": "Welcome to Online Course System!!"}

# Courses in the system
Cources = [
    {"id": 1, "title": "Web Development", "instructor": "V Jon", "category": "Web Dev",
     "level": "Beginner", "price": 999, "seats_left": 9},
    {"id": 2, "title": "Python for Beginners", "instructor": "John Watt", "category": "Python",
     "level": "Beginner", "price": 1200, "seats_left": 4},
    {"id": 3, "title": "Docker & Kubernetes", "instructor": "Charlie Davis", "category": "DevOps",
     "level": "Intermediate", "price": 1100, "seats_left": 6},
    {"id": 4, "title": "Machine Learning A-Z", "instructor": "David Wilson", "category": "Data Science",
     "level": "Advanced", "price": 1999, "seats_left": 4},
    {"id": 5, "title": "Advanced React", "instructor": "Jane Smith", "category": "Web Dev",
     "level": "Advanced", "price": 1499, "seats_left": 5},
    {"id": 6, "title": "UI/UX Design Basics", "instructor": "Bob Brown", "category": "Design",
     "level": "Beginner", "price": 799, "seats_left": 15},
]

# Summary endpoint
@app.get("/courses/summary")
def summary():
    total_courses = len(Cources)
    total_seats = sum(c["seats_left"] for c in Cources)
    free_courses_count = sum(1 for c in Cources if c["price"] == 0)
    category_count = {}
    most_expensive_course = None

    for course in Cources:
        category = course["category"]
        category_count[category] = category_count.get(category, 0) + 1
        if most_expensive_course is None or course["price"] > most_expensive_course["price"]:
            most_expensive_course = course

    return {
        "total_courses": total_courses,
        "free_courses_count": free_courses_count,
        "most_expensive_course": most_expensive_course,
        "total_seats": total_seats,
        "category_count": category_count
    }
# Browse courses
@app.get("/courses/browse")
def browse_courses(
    keyword: str = Query(None, min_length=1),
    category: str = Query(None),
    level: str = Query(None),
    max_price: int = Query(None, ge=0),
    sort_by: str = Query("price", regex="^(price|title|seats_left)$"),
    order: str = Query("asc", regex="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(3, ge=1)
):
    results = Cources
    if keyword:
        keyword_lower = keyword.lower()
        results = [c for c in results if keyword_lower in c["title"].lower() 
                                      or keyword_lower in c["instructor"].lower()
                                      or keyword_lower in c["category"].lower()]
    if category:
        results = [c for c in results if c["category"].lower() == category.lower()]
    if level:
        results = [c for c in results if c["level"].lower() == level.lower()]
    if max_price is not None:
        results = [c for c in results if c["price"] <= max_price]

    reverse = order == "desc"
    results = sorted(results, key=lambda c: c[sort_by], reverse=reverse)

    total_courses = len(results)
    total_pages = (total_courses + limit - 1) // limit
    paginated = results[(page - 1) * limit : page * limit]

    return {
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "total_courses": total_courses,
        "sort_by": sort_by,
        "order": order,
        "courses": paginated
    }
# Search courses
@app.get("/courses/search")
def search_courses(keyword: str = Query(..., min_length=1)):
    keyword_lower = keyword.lower()
    matches = [c for c in Cources if keyword_lower in c["title"].lower() 
                                  or keyword_lower in c["instructor"].lower() 
                                  or keyword_lower in c["category"].lower()]
    return {"total_found": len(matches), "matches": matches}

# Sort courses
@app.get("/courses/sort")
def sort_courses(sort_by: str = Query("price", regex="^(price|title|seats_left)$"),
                 order: str = Query("asc", regex="^(asc|desc)$")):
    reverse = order == "desc"
    sorted_courses = sorted(Cources, key=lambda c: c[sort_by], reverse=reverse)
    return {"sort_by": sort_by, "order": order, "total_courses": len(sorted_courses), "courses": sorted_courses}

# Pagination
@app.get("/courses/page")
def paginate_courses(page: int = Query(1, ge=1), limit: int = Query(3, ge=1)):
    total_courses = len(Cources)
    total_pages = (total_courses + limit - 1) // limit
    paginated_courses = Cources[(page - 1) * limit : page * limit]
    return {"page": page, "limit": limit, "total_pages": total_pages, "total_courses": total_courses, "courses": paginated_courses}

# Get course by ID
@app.get("/courses/{course_id}")
def get_course(course_id: int):
    course = next((c for c in Cources if c["id"] == course_id), None)
    if not course:
        raise HTTPException(status_code=404, detail="Course Not Found")
    return course

# Enrollments
enrollments = []
enrollment_counter = 1

@app.get("/enrollments")
def enroll_status():
    return {"total": len(enrollments), "enrollments": enrollments}

# Enrollment request model
class EnrollRequest(BaseModel):
    student_name: str = Field(..., min_length=2)
    course_id: int = Field(..., gt=0)
    email: EmailStr
    payment_method: str = Field(default="card")
    coupon_code: str = Field(default="")
    gift_enrollment: bool = Field(default=False)
    recipient_name: str = Field(default="")

# Helper functions
def find_course(course_id):
    return next((c for c in Cources if c["id"] == course_id), None)

def calculate_enrollment_fee(price, seats_left, coupon_code):
    final_price = price
    if seats_left > 5:
        final_price *= 0.9
    if coupon_code == "STUDENT20":
        final_price *= 0.8
    elif coupon_code == "FLAT500":
        final_price -= 500
    elif coupon_code != "":
        return "Invalid Coupon"
    if final_price < 0:
        final_price = 0
    return final_price

# Create enrollment
@app.post("/enrollments")
def create_enrollment(request: EnrollRequest):
    global enrollment_counter
    if request.gift_enrollment and not request.recipient_name.strip():
        raise HTTPException(status_code=400, detail="Recipient name is required for gift enrollment")

    course = find_course(request.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course Not Found")
    if course["seats_left"] <= 0:
        raise HTTPException(status_code=400, detail="Course is full")

    final_fees = calculate_enrollment_fee(course["price"], course["seats_left"], request.coupon_code)
    if final_fees == "Invalid Coupon":
        raise HTTPException(status_code=400, detail="Invalid Coupon")

    discounts = []
    if course["seats_left"] > 5:
        discounts.append("10% Early-bird")
    if request.coupon_code == "STUDENT20":
        discounts.append("20% STUDENT20")
    elif request.coupon_code == "FLAT500":
        discounts.append("500 OFF")

    course["seats_left"] -= 1
    final_recipient = request.recipient_name if request.gift_enrollment else request.student_name

    enrollment = {
        "enrollment_id": enrollment_counter,
        "student_name": request.student_name,
        "course_title": course["title"],
        "instructor": course["instructor"],
        "original_price": course["price"],
        "discount_applied": discounts,
        "final_fees": final_fees,
        "recipient_name": final_recipient,
        "gift_enrollment": request.gift_enrollment,
        "payment_method": request.payment_method
    }

    enrollments.append(enrollment)
    enrollment_counter += 1
    return enrollment

# Create course
class NewCourse(BaseModel):
    title: str = Field(..., min_length=2)
    instructor: str = Field(..., min_length=2)
    category: str = Field(..., min_length=2)
    level: str = Field(..., min_length=2)
    price: int = Field(..., ge=0)
    seats_left: int = Field(..., gt=0)

@app.post("/courses", status_code=201)
def create_course(course: NewCourse):
    if any(course.title.lower() == c["title"].lower() for c in Cources):
        raise HTTPException(status_code=400, detail="Course with title already exists")
    new_id = max([c["id"] for c in Cources], default=0) + 1
    new_course = course.dict()
    new_course["id"] = new_id
    Cources.append(new_course)
    return new_course

# Update course
@app.put("/courses/{course_id}")
def update_course(course_id: int,
                  price: int | None = Query(None, ge=0),
                  seats_left: int | None = Query(None, ge=0)):
    course = find_course(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course Not Found")
    if price is not None:
        course["price"] = price
    if seats_left is not None:
        course["seats_left"] = seats_left
    return {"message": "Course updated successfully", "course": course}

# Delete course
@app.delete("/courses/{course_id}")
def delete_course(course_id: int):
    course = find_course(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if any(e["course_title"] == course["title"] for e in enrollments):
        raise HTTPException(status_code=400, detail="Cannot delete course with enrolled students")
    Cources.remove(course)
    return {"message": f"Course '{course['title']}' deleted successfully"}

# Wishlist
wishlist = []

@app.post("/wishlist/add")
def add_to_wishlist(student_name: str = Query(..., min_length=2),
                    course_id: int = Query(..., gt=0)):
    course = find_course(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if any(item["student_name"] == student_name and item["course_id"] == course_id for item in wishlist):
        raise HTTPException(status_code=400, detail="Course already in wishlist for this student")
    item = {"student_name": student_name, "course_id": course_id,
            "course_title": course["title"], "price": course["price"]}
    wishlist.append(item)
    return {"message": "Course added to wishlist", "item": item}

@app.get("/wishlist")
def get_wishlist():
    total_value = sum(item["price"] for item in wishlist)
    return {"total_items": len(wishlist), "total_value": total_value, "wishlist": wishlist}

@app.delete("/wishlist/remove/{course_id}")
def remove_from_wishlist(course_id: int, student_name: str = Query(..., min_length=2)):
    item = next((w for w in wishlist if w["course_id"] == course_id and w["student_name"] == student_name), None)
    if not item:
        raise HTTPException(status_code=404, detail="Wishlist item not found for this student")
    wishlist.remove(item)
    return {"message": f"Course '{item['course_title']}' removed from {student_name}'s wishlist"}

# Enroll all wishlist items
class EnrollAllRequest(BaseModel):
    student_name: str = Field(..., min_length=2)
    payment_method: str = Field(default="card")

@app.post("/wishlist/enroll-all")
def enroll_all_wishlist(request: EnrollAllRequest):
    global enrollment_counter
    student_name = request.student_name
    student_wishlist = [w for w in wishlist if w["student_name"] == student_name]
    if not student_wishlist:
        raise HTTPException(status_code=404, detail="No wishlist items found for this student")

    enrolled_confirmations = []
    total_fee = 0

    for w in student_wishlist:
        course = find_course(w["course_id"])
        if not course or course["seats_left"] <= 0:
            continue
        final_fees = calculate_enrollment_fee(course["price"], course["seats_left"], coupon_code="")
        discounts = ["10% Early-bird"] if course["seats_left"] > 5 else []
        course["seats_left"] -= 1
        enrollment = {
            "enrollment_id": enrollment_counter,
            "student_name": student_name,
            "course_title": course["title"],
            "instructor": course["instructor"],
            "original_price": course["price"],
            "discount_applied": discounts,
            "final_fees": final_fees,
            "recipient_name": student_name,
            "gift_enrollment": False,
            "payment_method": request.payment_method
        }
        enrollments.append(enrollment)
        enrolled_confirmations.append(enrollment)
        total_fee += final_fees
        enrollment_counter += 1

    # Remove enrolled items
    wishlist[:] = [w for w in wishlist if not (w["student_name"] == student_name and any(e["course_title"] == find_course(w["course_id"])["title"] for e in enrolled_confirmations))]

    return {"message": f"Enrolled {len(enrolled_confirmations)} courses for {student_name}",
            "total_enrolled": len(enrolled_confirmations),
            "grand_total_fee": total_fee,
            "enrollments": enrolled_confirmations}

# Search enrollments
@app.get("/enrollments/search")
def search_enrollments(student_name: str = Query(..., min_length=1)):
    keyword = student_name.lower()
    matches = [e for e in enrollments if keyword in e["student_name"].lower()]
    return {"total_found": len(matches), "matches": matches}

# Sort enrollments
@app.get("/enrollments/sort")
def sort_enrollments(order: str = Query("asc", regex="^(asc|desc)$")):
    reverse = order == "desc"
    sorted_enrollments = sorted(enrollments, key=lambda e: e["final_fees"], reverse=reverse)
    return {"order": order, "total_enrollments": len(sorted_enrollments), "enrollments": sorted_enrollments}

# Paginate enrollments
@app.get("/enrollments/page")
def paginate_enrollments(page: int = Query(1, ge=1), limit: int = Query(3, ge=1)):
    total = len(enrollments)
    total_pages = (total + limit - 1) // limit
    paginated = enrollments[(page - 1) * limit : page * limit]
    return {"page": page, "limit": limit, "total_pages": total_pages, "total_enrollments": total, "enrollments": paginated}

# Browse courses
@app.get("/courses/browse")
def browse_courses(
    keyword: str = Query(None, min_length=1),
    category: str = Query(None),
    level: str = Query(None),
    max_price: int = Query(None, ge=0),
    sort_by: str = Query("price", regex="^(price|title|seats_left)$"),
    order: str = Query("asc", regex="^(asc|desc)$"),
    page: int = Query(1, ge=1),
    limit: int = Query(3, ge=1)
):
    results = Cources
    if keyword:
        keyword_lower = keyword.lower()
        results = [c for c in results if keyword_lower in c["title"].lower() 
                                      or keyword_lower in c["instructor"].lower()
                                      or keyword_lower in c["category"].lower()]
    if category:
        results = [c for c in results if c["category"].lower() == category.lower()]
    if level:
        results = [c for c in results if c["level"].lower() == level.lower()]
    if max_price is not None:
        results = [c for c in results if c["price"] <= max_price]

    reverse = order == "desc"
    results = sorted(results, key=lambda c: c[sort_by], reverse=reverse)

    total_courses = len(results)
    total_pages = (total_courses + limit - 1) // limit
    paginated = results[(page - 1) * limit : page * limit]

    return {
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "total_courses": total_courses,
        "sort_by": sort_by,
        "order": order,
        "courses": paginated
    }