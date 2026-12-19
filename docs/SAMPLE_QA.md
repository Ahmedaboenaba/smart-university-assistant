# Sample Questions and Answers

All policies and student records below are fictional examples from this
repository. They are not official university rules or real student data.

## University information questions

1. **How is the overall course mark calculated?**  
   It is the arithmetic mean of the assignment, midterm, and final marks; each
   component is weighted equally.  
   Source: `academic_regulations.txt`.

2. **What overall course mark is a pass?**  
   An overall mark of 50 or higher is a pass. The example does not require a
   separate minimum mark in an individual component.  
   Source: `academic_regulations.txt`.

3. **What are the grade boundaries?**  
   A is 85 or above; B is 70 to below 85; C is 60 to below 70; D is 50 to
   below 60; F is below 50.  
   Source: `academic_regulations.txt`.

4. **When may I add or drop a course?**  
   The illustrative guide says the first five business days of the term.
   Actual university dates are not provided.  
   Source: `registration_guide.txt`.

5. **What identification should I bring to an exam?**  
   Bring a current student identification card and show it if asked by an exam
   supervisor.  
   Source: `exam_guidelines.txt`.

6. **What is the prerequisite passing mark in this example?**  
   A prerequisite course is considered completed with an overall mark of at
   least 50, using the same equal-weight arithmetic mean.  
   Source: `registration_guide.txt`.

## Student analysis questions

1. **What is Amira Haddad's average?**  
   The tool finds Amira in the fictional CSV as `SAMPLE-1001`. The marks are
   92, 88, and 95, giving an average of approximately **91.67** and grade
   **A**.

2. **What is the average and grade for `SAMPLE-1002`?**  
   The marks are 76, 71, and 68. The average is approximately **71.67**,
   which is grade **B**.

3. **Did `SAMPLE-1004` pass?**  
   The marks are 43, 48, and 39. The average is approximately **43.33**,
   grade **F**, so the local tool reports **Not pass**.

4. **What are the class statistics?**  
   The dataset contains 18 students. The calculated class average is
   approximately **70.19**; the highest student average is approximately
   **96.67** and the lowest approximately **43.33**.

These values are computed from the current `data/students.csv` by the existing
student analyzer. The AI model is not asked to calculate them.

## Tool-calling scenarios

### Calculate an average by name

The user asks: “What is Amira Haddad's average?” The model may call
`calculate_student_average_tool` with:

```json
{"student_name": "Amira Haddad"}
```

The local tool resolves the matching CSV row, calculates the average through
`student_analyzer.py`, and returns the record and result. The source is
reported as fictional student CSV data (`students.csv`), not as a university
guide.

### Check pass status by ID

The user asks: “Did `SAMPLE-1004` pass?” The model may call
`check_student_pass_status_tool` with:

```json
{"student_id": "SAMPLE-1004"}
```

The tool returns an average of approximately **43.33**, grade **F**, and
`passed: false` / **Not pass**.

If the user provides a name that matches more than one CSV row, the local tool
does not choose between them; it asks for the student ID. If no row matches,
the tool returns a clear not-found error.

## Information not found in the documents

**Question:** “What is the scholarship application deadline?”  
**Expected behavior:** State that the supplied documents do not provide a
scholarship deadline. Do not invent a date. `registration_guide.txt` mentions
an illustrative add/drop period, but that is not a scholarship deadline and
must not be treated as an answer.

TF-IDF may retrieve a loosely related excerpt because of shared words such as
“deadline.” The assistant is instructed to judge relevance and not present
such an excerpt as evidence for an unsupported answer.
