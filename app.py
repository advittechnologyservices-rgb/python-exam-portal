import os, json, sqlite3, secrets, hashlib, time, base64
import threading
from datetime import datetime, timezone
from functools import wraps
import requests
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify, abort

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get('DATABASE_PATH', os.path.join(BASE, 'exam.db'))
app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-before-deploying-' + secrets.token_hex(16))
DURATION_SECONDS = 180 * 60

# Correct answers are kept server-side and are never sent to the candidate browser.
MCQS = [
('Mutable Default Arguments', 'What is printed by three calls: add_item(10), add_item(20), add_item(30, []) where data=[] is the default and each call appends item?', ['[10], [20], [30]', '[10], [10, 20], [30]', '[10], [10, 20], [10, 20, 30]', 'Error'], 1,
'''def add_item(item, data=[]):\n    data.append(item)\n    return data\nprint(add_item(10))\nprint(add_item(20))\nprint(add_item(30, []))'''),
('Boolean Evaluation', 'What is the output of [] or {} or 0 or "Python"?', ['[]', '{}', '0', 'Python'], 3, 'print([] or {} or 0 or "Python")'),
('List Reference', 'After b=a, c=a[:], then b.append(4) and c.append(5), what are a, b and c?', ['[1,2,3,4], [1,2,3,4], [1,2,3,5]', '[1,2,3], [1,2,3,4], [1,2,3,5]', '[1,2,3,4,5], [1,2,3,4], [1,2,3,5]', 'Error'], 0, 'a=[1,2,3]\nb=a\nc=a[:]\nb.append(4)\nc.append(5)\nprint(a,b,c)'),
('Tuple and Mutable Objects', 'What happens when data[2].append(5) is executed for data=(1,2,[3,4])?', ['TypeError', '(1, 2, [3, 4])', '(1, 2, [3, 4, 5])', '(1, 2, 5)'], 2, 'data=(1,2,[3,4])\ndata[2].append(5)\nprint(data)'),
('Python Identity', 'Which statement is reliable about `is` for separately written integer literals 256 and 1000?', ['Both are always True', 'Both are always False', 'True, False', 'Identity is implementation/context dependent; use == for value equality'], 3, 'a=256; b=256; x=1000; y=1000\nprint(a is b, x is y)'),
('Dictionary Keys', 'What is the result of {True:"A", 1:"B", 1.0:"C"}?', ['Three separate keys', 'One key whose value is C', 'Two keys', 'TypeError'], 1, 'data={True:"A",1:"B",1.0:"C"}\nprint(data)'),
('Exception Handling', 'What is printed by try/except/finally when ValueError is raised in try?', ['A', 'A B', 'A B C', 'B C'], 2, 'try:\n print("A")\n raise ValueError()\nexcept ValueError:\n print("B")\nfinally:\n print("C")'),
('Loop and Else', 'A for loop over range(3) has a break only if i==5. What does its else clause do?', ['No output', 'Prints Completed', 'Raises an error', 'Prints None'], 1, 'for i in range(3):\n if i==5: break\nelse:\n print("Completed")'),
('Shallow Copy', 'After b=copy.copy(a) for a=[[1,2],[3,4]], then b[0].append(5), what is a?', ['[[1,2],[3,4]]', '[[1,2,5],[3,4]]', '[[1,2],[3,4,5]]', 'Error'], 1, 'import copy\na=[[1,2],[3,4]]\nb=copy.copy(a)\nb[0].append(5)\nprint(a)'),
('Generator Behavior', 'What does list(g) contain when a generator yields 1 and 2 then returns 3?', ['[1,2,3]', '[1,2]', '[1,2,None]', 'Error'], 1, 'def numbers():\n yield 1\n yield 2\n return 3\nprint(list(numbers()))'),
('Lambda Closure', 'What is [f() for f in funcs] when lambdas capture loop variable i in a loop range(3)?', ['[0,1,2]', '[2,2,2]', '[1,1,1]', 'Error'], 1, 'funcs=[]\nfor i in range(3): funcs.append(lambda: i)\nprint([f() for f in funcs])'),
('Set Operations', 'What does a ^ b return for a={1,2,3} and b={3,4,5}?', ['{3}', '{1,2,3,4,5}', '{1,2,4,5}', '{1,2}'], 2, 'a={1,2,3}; b={3,4,5}\nprint(a ^ b)'),
('String Immutability', 'What happens when assigning s[0]="J" for s="Python"?', ['Jython', 'Python', 'TypeError', 'IndexError'], 2, 's="Python"\ns[0]="J"'),
('Unpacking', 'What are a, b, c after a,*b,c=[10,20,30,40,50]?', ['10, [20,30,40], 50', '10, 20, 50', '[10], [20,30,40], [50]', 'Error'], 0, 'a,*b,c=[10,20,30,40,50]\nprint(a,b,c)'),
('Function Scope', 'What happens when a function reads and assigns x without global/nonlocal declaration?', ['Prints 11', 'Prints 10', 'UnboundLocalError', 'NameError'], 2, 'x=10\ndef test():\n x=x+1\n print(x)\ntest()'),
('Dictionary Comprehension', 'What is the dictionary from {x:x*x for x in [1,2,2,3]}?', ['Duplicate key entries remain', '{1:1, 2:4, 3:9}', '[1,4,4,9]', 'Error'], 1, 'data={x:x*x for x in [1,2,2,3]}\nprint(data)'),
('Inheritance and MRO', 'For D(B,C), where B overrides show and C inherits A.show, which method runs?', ['A.show', 'B.show', 'C.show', 'TypeError'], 1, 'class A:\n def show(self): print("A")\nclass B(A):\n def show(self): print("B")\nclass C(A): pass\nclass D(B,C): pass\nD().show()'),
('Decorators', 'What is the output order for a decorator that prints Before, calls the function, then prints After?', ['Inside, Before, After', 'Before, Inside, After', 'After, Inside, Before', 'Error'], 1, 'def decorator(func):\n def wrapper():\n  print("Before"); func(); print("After")\n return wrapper\n@decorator\ndef test(): print("Inside")\ntest()'),
('Chained Comparisons', 'What do 10 > 5 > 2 and 10 > 5 < 2 evaluate to?', ['True, True', 'True, False', 'False, True', 'False, False'], 1, 'print(10 > 5 > 2)\nprint(10 > 5 < 2)'),
('List Multiplication', 'What happens after a=[[0]*2]*3 and a[0][0]=10?', ['Only first row changes', 'All three rows change', 'Only last row changes', 'Error'], 1, 'a=[[0]*2]*3\na[0][0]=10\nprint(a)'),
('Zip Function', 'What is list(zip([1,2,3],["a","b"]))?', ['Includes None for missing value', '[(1,"a"),(2,"b")]', 'Includes empty string', 'ValueError'], 1, 'print(list(zip([1,2,3],["a","b"])))'),
('Nonlocal Keyword', 'What does outer() return after inner() uses nonlocal x and increments x from 10 by 5?', ['10', '15', '5', 'Error'], 1, 'def outer():\n x=10\n def inner():\n  nonlocal x\n  x+=5\n inner()\n return x\nprint(outer())'),
('Iterators', 'What is printed by next(a), list(a), list(a) for a=iter([1,2,3])?', ['1, [1,2,3], [1,2,3]', '1, [2,3], []', '1, [2,3], None', 'Error'], 1, 'a=iter([1,2,3])\nprint(next(a)); print(list(a)); print(list(a))'),
('Any and All', 'What do any([0,"",None,False]) and all([1,2,0,4]) return?', ['True, True', 'False, False', 'True, False', 'False, True'], 1, 'print(any([0,"",None,False]))\nprint(all([1,2,0,4]))'),
('Finally and Return', 'What does a function return if try returns 10 and finally returns 20?', ['10', '20', 'None', 'Error'], 1, 'def test():\n try: return 10\n finally: return 20\nprint(test())'),
('Floating-Point Equality', 'What is the usual result of 0.1 + 0.2 == 0.3 in Python?', ['True', 'False', 'None', 'TypeError'], 1, 'print(0.1+0.2 == 0.3)'),
('Walrus Operator', 'What is the result of [y for x in [1,2,3,4] if (y:=x*2)>4]?', ['[2,4,6,8]', '[6,8]', '[4,6,8]', 'Error'], 1, 'data=[1,2,3,4]\nresult=[y for x in data if (y:=x*2)>4]\nprint(result)'),
('Class Variables', 'If values=[] is a class attribute, what does b.values show after a.values.append(10)?', ['[]', '[10]', 'None', 'AttributeError'], 1, 'class Test:\n values=[]\na=Test(); b=Test(); a.values.append(10)\nprint(b.values)'),
('Context Managers', 'What is the main purpose of the with statement?', ['Create a loop', 'Manage resources and guarantee cleanup', 'Handle only syntax errors', 'Execute code asynchronously'], 1, 'with open("file.txt") as f: pass'),
('Threading and GIL', 'Which statement best describes the traditional CPython GIL?', ['Threads always execute Python bytecode simultaneously', 'It prevents all concurrency', 'It generally limits simultaneous Python-bytecode execution by threads in one interpreter; threads can still help I/O-bound work', 'It prevents multiprocessing'], 2, 'Conceptual question'),
]

CODING = [
('Second-highest unique number','Implement `solve(numbers)` and return the second-highest distinct number. Return None if fewer than two distinct values exist. Do not use sort() or sorted().','def solve(numbers):\n    # your code\n    pass', [('[10,20,30,30,40,40,50]', '40'), ('[-5,-1,-3]', '-3'), ('[7,7,7]', 'None'), ('[]', 'None')]),
('Flatten nested list using recursion','Implement `solve(data)` to flatten nested lists of arbitrary depth while preserving order.','def solve(data):\n    # your code\n    pass', [('[1,[2,[3,4],5],[6,[7,8]]]', '[1,2,3,4,5,6,7,8]'), ('[]','[]'), ('[1,[2],3]','[1,2,3]')]),
('First non-repeating character','Implement `solve(text)`. Ignore spaces, remain case-sensitive, and return the first character occurring once or None.','def solve(text):\n    # your code\n    pass', [('swiss','w'), ('aabb','None'), ('a b c','a')]),
('Find missing numbers','Implement `solve(numbers, n)` returning all missing integers from 1 through n in ascending order. Do not use set difference.','def solve(numbers, n):\n    # your code\n    pass', [('[1,2,4,6,8,9]', 'n=10 -> [3,5,7,10]'), ('[]','n=4 -> [1,2,3,4]'), ('[1,2,3]','n=3 -> []')]),
('Server log report','Implement `solve(logs)` returning INFO/WARNING/ERROR counts, unique error messages in first-seen order, and most frequent error message.','def solve(logs):\n    # your code\n    pass', [('provided sample logs','INFO=2, WARNING=1, ERROR=3; unique errors: SSH connection failed, Disk timeout; most frequent: SSH connection failed')]),
('Move zeros in place','Implement `solve(numbers)` to move zeros to the end, preserving nonzero order. Modify the list in place and return it.','def solve(numbers):\n    # your code\n    pass', [('[0,5,0,3,8,0,2]','[5,3,8,2,0,0,0]'), ('[0,0]','[0,0]'), ('[1,2]','[1,2]')]),
('Find duplicates without set','Implement `solve(numbers)` returning each duplicated value once, ordered by its second occurrence.','def solve(numbers):\n    # your code\n    pass', [('[1,2,3,2,4,5,1,6,3]','[2,1,3]'), ('[1,1,1,2,2]','[1,2]'), ('[1,2,3]','[]')]),
('Longest consecutive sequence','Implement `solve(numbers)` returning the length of the longest consecutive integer sequence. Target O(n).','def solve(numbers):\n    # your code\n    pass', [('[100,4,200,1,3,2]','4'), ('[]','0'), ('[1,2,2,3]','3')]),
('Rotate array right','Implement `solve(numbers, k)` to rotate a list right by k positions. Return the rotated list.','def solve(numbers, k):\n    # your code\n    pass', [('[1,2,3,4,5,6], 2','[5,6,1,2,3,4]'), ('[1,2], 5','[2,1]'), ('[], 3','[]')]),
('Anagram checker','Implement `solve(a, b)` returning True if strings are anagrams, ignoring case and spaces.','def solve(a, b):\n    # your code\n    pass', [('Dormitory / Dirty room','True'), ('listen / silent','True'), ('hello / world','False')]),
('Longest substring without repeats','Implement `solve(text)` returning the length of the longest substring without repeating characters. Target O(n).','def solve(text):\n    # your code\n    pass', [('abcabcbb','3'), ('bbbbb','1'), ('pwwkew','3'), ('','0')]),
('Merge sorted lists','Implement `solve(a,b)` merging two already sorted lists without sort() or sorted().','def solve(a, b):\n    # your code\n    pass', [('[1,3,5,7] / [2,4,6,8]','[1,2,3,4,5,6,7,8]'), ('[] / [1,2]','[1,2]')]),
('Most frequent word','Implement `solve(text)` returning the most frequent word, ignoring case and punctuation. Ties go to the word that first appeared.','def solve(text):\n    # your code\n    pass', [('python is easy and python is powerful','python'), ('Red blue red','red')]),
('Flatten nested list iteratively','Implement `solve(data)` to flatten nested lists without recursion.','def solve(data):\n    # your code\n    pass', [('[1,[2,[3,4]],[5,6]]','[1,2,3,4,5,6]'), ('[]','[]')]),
('Two-sum unique pairs','Implement `solve(numbers,target)` returning unique value-pairs whose sum equals target. Each pair must be ascending; pairs ordered by first discovery. Target O(n) expected.','def solve(numbers, target):\n    # your code\n    pass', [('[2,7,11,15,3,6], 9','[(2,7),(3,6)]'), ('[1,1,1,1], 2','[(1,1)]')]),
('Balanced brackets','Implement `solve(text)` to validate (), [] and {} brackets. Ignore non-bracket characters.','def solve(text):\n    # your code\n    pass', [('{[()]}','True'), ('{[(])}','False'), ('abc','True'), ('(','False')]),
('Missing and repeating','Implement `solve(numbers)` for an array of length n containing values 1..n, with one missing and one repeated. Return a dict with missing and repeating. Do not use set().','def solve(numbers):\n    # your code\n    pass', [('[1,2,3,4,4,6]','{"missing":5,"repeating":4}')]),
('Retry decorator','Implement `retry(attempts)` decorator. Retry a decorated function up to attempts times when it raises an Exception; return on success and re-raise the last exception after all attempts.','def retry(attempts):\n    # implement decorator factory\n    pass', [('function fails twice then returns 7','returns 7 after 3 calls'), ('function always fails, attempts=3','raises final exception after 3 calls')]),
('Maximum subarray sum','Implement `solve(numbers)` returning the maximum sum of a contiguous non-empty subarray. Target O(n).','def solve(numbers):\n    # your code\n    pass', [('[-2,1,-3,4,-1,2,1,-5,4]','6'), ('[-5,-2,-8]','-2'), ('[3]','3')]),
('Server failure counts','Implement `solve(logs)` counting FAIL entries per server. Return only servers with more than one failure, ordered by descending count; ties retain first-seen server order.','def solve(logs):\n    # your code\n    pass', [('server1:SUCCESS, server2:FAIL, server1:FAIL, server2:FAIL, server3:FAIL, server2:FAIL, server1:FAIL','{"server2":3,"server1":2}')]),
]

def db():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db()
    con.executescript('''
    CREATE TABLE IF NOT EXISTS candidates(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, token TEXT UNIQUE NOT NULL, started REAL NOT NULL, deadline REAL NOT NULL, submitted REAL, mcq_answers TEXT, code_answers TEXT, mcq_score INTEGER DEFAULT 0, code_score INTEGER DEFAULT 0, total_score INTEGER DEFAULT 0, status TEXT DEFAULT 'in_progress');
    CREATE TABLE IF NOT EXISTS submissions(id INTEGER PRIMARY KEY, candidate_id INTEGER NOT NULL, question_no INTEGER NOT NULL, source TEXT, score INTEGER DEFAULT 0, feedback TEXT, FOREIGN KEY(candidate_id) REFERENCES candidates(id));
    ''')
    con.commit(); con.close()

init_db()

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get('admin'): return redirect(url_for('admin_login'))
        return fn(*args, **kwargs)
    return wrapper

def candidate_row():
    token = session.get('candidate_token')
    if not token: return None
    con=db(); row=con.execute('SELECT * FROM candidates WHERE token=?',(token,)).fetchone(); con.close()
    return row

def public_mcqs():
    return [{'number':i+1,'topic':q[0],'question':q[1],'options':q[2],'snippet':q[4]} for i,q in enumerate(MCQS)]

def public_coding():
    return [{'number':i+31,'title':q[0],'prompt':q[1],'starter':q[2]} for i,q in enumerate(CODING)]

@app.route('/')
def index():
    row=candidate_row()
    if row: return redirect(url_for('exam'))
    return render_template('index.html')

@app.route('/register', methods=['POST'])
def register():
    name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower()
    if len(name)<2 or '@' not in email:
        flash('Enter a valid name and email address.'); return redirect(url_for('index'))
    con=db()
    existing=con.execute('SELECT * FROM candidates WHERE email=? AND status="in_progress"',(email,)).fetchone()
    if existing:
        token=existing['token']
    else:
        token=secrets.token_urlsafe(32); now=time.time()
        con.execute('INSERT INTO candidates(name,email,token,started,deadline) VALUES(?,?,?,?,?)',(name,email,token,now,now+DURATION_SECONDS)); con.commit()
    con.close(); session['candidate_token']=token
    return redirect(url_for('exam'))

@app.route('/exam')
def exam():
    row=candidate_row()
    if not row: return redirect(url_for('index'))
    if row['status']=='submitted': return render_template('submitted.html',row=row)
    return render_template('exam.html', mcqs=public_mcqs(), coding=public_coding(), deadline=row['deadline'], candidate=row)

@app.route('/save', methods=['POST'])
def save():
    row=candidate_row()
    if not row or row['status']!='in_progress': return jsonify({'ok':False,'error':'No active exam'}),403
    payload=request.get_json(silent=True) or {}
    con=db(); con.execute('UPDATE candidates SET mcq_answers=?, code_answers=? WHERE id=?',(json.dumps(payload.get('mcq',{})),json.dumps(payload.get('code',{})),row['id'])); con.commit(); con.close()
    return jsonify({'ok':True})

@app.route('/submit', methods=['POST'])

def grade_submission_in_background(candidate_id, code):
    code_score = 0
    details = []

    for i, q in enumerate(CODING):
        source = code.get(str(i + 31), '')
        score, feedback = grade_code(i, source)
        code_score += score
        details.append((i + 31, source, score, feedback))

    con = db()

    for no, source, score, feedback in details:
        con.execute(
            '''INSERT INTO submissions
            (candidate_id, question_no, source, score, feedback)
            VALUES (?, ?, ?, ?, ?)''',
            (candidate_id, no, source, score, feedback)
        )

    row = con.execute(
        'SELECT mcq_score FROM candidates WHERE id=?',
        (candidate_id,)
    ).fetchone()

    mcq_score = row['mcq_score'] if row else 0
    total = mcq_score + code_score

    con.execute(
        '''UPDATE candidates
        SET code_score=?, total_score=?, submitted=?,
        status='submitted'
        WHERE id=?''',
        (code_score, total, time.time(), candidate_id)
    )

    con.commit()
    con.close()


@app.route('/submit', methods=['POST'])
def submit():
    row = candidate_row()

    if not row:
        return jsonify({'ok': False, 'error': 'No active exam'}), 403

    if row['status'] in ('grading', 'submitted'):
        return jsonify({'ok': True, 'status': row['status']})

    payload = request.get_json(silent=True) or {}
    mcq = payload.get('mcq', {})
    code = payload.get('code', {})

    if time.time() > row['deadline'] + 30:
        code = {}

    mcq_score = sum(
        2 for i, q in enumerate(MCQS)
        if str(mcq.get(str(i + 1), '')) == str(q[3])
    )

    con = db()
    con.execute(
        '''UPDATE candidates
        SET mcq_answers=?, code_answers=?,
        mcq_score=?, status='grading'
        WHERE id=? AND status='in_progress' ''',
        (json.dumps(mcq), json.dumps(code), mcq_score, row['id'])
    )
    con.commit()
    con.close()

    worker = threading.Thread(
        target=grade_submission_in_background,
        args=(row['id'], code),
        daemon=True
    )
    worker.start()

    return jsonify({
        'ok': True,
        'status': 'grading'
    }), 202


@app.route('/submission-status')
def submission_status():
    row = candidate_row()

    if not row:
        return jsonify({'error': 'Candidate not found'}), 403

    return jsonify({'status': row['status']})


def grade_code(index, source):
    if not source or not source.strip(): return 0,'No code submitted.'
    api_key=os.environ.get('JUDGE0_API_KEY','').strip()
    api_url=os.environ.get('JUDGE0_URL','https://judge0-ce.p.rapidapi.com/submissions?base64_encoded=true&wait=true')
    if not api_key: return 0,'Automatic grader is not configured. Admin must set JUDGE0_API_KEY; submission retained.'
    # Candidate code runs on Judge0, not inside the Flask/Render web process.
    tests=CODING[index][3]
    # For a managed external Judge0 deployment, use a per-question harness. A generic
    # harness accepts a solve() function and tests the declared cases.
    harness=build_harness(index, tests)
    program=source+'\n\n'+harness
    encoded=base64.b64encode(program.encode()).decode()
    headers={'content-type':'application/json','X-RapidAPI-Key':api_key,'X-RapidAPI-Host':os.environ.get('JUDGE0_HOST','judge0-ce.p.rapidapi.com')}
    body={'language_id':71,'source_code':encoded,'stdin':base64.b64encode(b'').decode(),'cpu_time_limit':2,'wall_time_limit':5,'memory_limit':65536}
    try:
        response=requests.post(api_url,headers=headers,json=body,timeout=15)
        response.raise_for_status(); result=response.json()
        status=(result.get('status') or {}).get('id')
        if status==3: return 8,'All hidden tests passed.'
        if status in (4,5,6,7,8,9,10,11,12): return 0,(result.get('stderr') or result.get('compile_output') or (result.get('status') or {}).get('description') or 'Tests failed')[:500]
        return 0,'Grader did not return a completed result. Check Judge0 configuration.'
    except Exception as exc:
        return 0,'Grader service error: '+str(exc)[:250]

def build_harness(index, tests):
    """Return server-side tests for one coding question (never sent to candidates)."""
    harnesses = {
        0: '''assert solve([10,20,30,30,40,40,50]) == 40
assert solve([-5,-1,-3]) == -3
assert solve([7,7,7]) is None
assert solve([]) is None
assert solve([0,-1]) == -1
assert solve([5,4,3,2,1]) == 4
print("OK")''',
        1: '''assert solve([1,[2,[3,4],5],[6,[7,8]]]) == [1,2,3,4,5,6,7,8]
assert solve([]) == []
assert solve([1,[2],3]) == [1,2,3]
assert solve([[[[]]]]) == []
assert solve([1, ["x", [True]], None]) == [1,"x",True,None]
print("OK")''',
        2: '''assert solve("swiss") == "w"
assert solve("aabb") is None
assert solve("a b c") == "a"
assert solve("  ") is None
assert solve("aA") == "a"
assert solve("a a b") == "b"
print("OK")''',
        3: '''assert solve([1,2,4,6,8,9],10) == [3,5,7,10]
assert solve([],4) == [1,2,3,4]
assert solve([1,2,3],3) == []
assert solve([1,2,3,4],4) == []
assert solve([2,4],5) == [1,3,5]
print("OK")''',
        4: '''logs=["INFO: Server started","ERROR: SSH connection failed","WARNING: High CPU usage","ERROR: Disk timeout","INFO: Test execution started","ERROR: SSH connection failed"]
r=solve(logs)
assert r["INFO"]==2 and r["WARNING"]==1 and r["ERROR"]==3
assert r["unique_errors"]==["SSH connection failed","Disk timeout"]
assert r["most_frequent_error"]=="SSH connection failed"
r=solve(["INFO: up", "WARNING: hot"])
assert r["INFO"]==1 and r["WARNING"]==1 and r["ERROR"]==0
assert r["unique_errors"]==[] and r["most_frequent_error"] is None
print("OK")''',
        5: '''a=[0,5,0,3,8,0,2]
r=solve(a)
assert r==[5,3,8,2,0,0,0] and a==[5,3,8,2,0,0,0]
assert solve([0,0])==[0,0]
assert solve([1,2])==[1,2]
assert solve([])==[]
assert solve([0,-1,0,2])==[-1,2,0,0]
print("OK")''',
        6: '''assert solve([1,2,3,2,4,5,1,6,3]) == [2,1,3]
assert solve([1,1,1,2,2]) == [1,2]
assert solve([1,2,3]) == []
assert solve([]) == []
assert solve([4,4,4,4]) == [4]
print("OK")''',
        7: '''assert solve([100,4,200,1,3,2]) == 4
assert solve([]) == 0
assert solve([1,2,2,3]) == 3
assert solve([-2,-1,0]) == 3
assert solve([9,1,8,2,7,3]) == 3
assert solve([5,5,5]) == 1
print("OK")''',
        8: '''assert solve([1,2,3,4,5,6],2)==[5,6,1,2,3,4]
assert solve([1,2],5)==[2,1]
assert solve([],3)==[]
assert solve([1,2,3],0)==[1,2,3]
assert solve([1,2,3],3)==[1,2,3]
assert solve([1,2,3],-1)==[2,3,1]
print("OK")''',
        9: '''assert solve("Dormitory","Dirty room") is True
assert solve("listen","silent") is True
assert solve("hello","world") is False
assert solve("A gentleman","Elegant man") is True
assert solve("","") is True
print("OK")''',
        10: '''assert solve("abcabcbb")==3
assert solve("bbbbb")==1
assert solve("pwwkew")==3
assert solve("")==0
assert solve("abcdef")==6
assert solve("abba")==2
print("OK")''',
        11: '''assert solve([1,3,5,7],[2,4,6,8])==[1,2,3,4,5,6,7,8]
assert solve([],[1,2])==[1,2]
assert solve([1,2],[])==[1,2]
assert solve([1,2,2],[2,3])==[1,2,2,2,3]
assert solve([],[])==[]
print("OK")''',
        12: '''assert solve("python is easy and python is powerful")=="python"
assert solve("Red blue red")=="red"
assert solve("one two")=="one"
assert solve("Hello, hello! WORLD.")=="hello"
assert solve("!!! ...") is None
print("OK")''',
        13: '''assert solve([1,[2,[3,4]],[5,6]])==[1,2,3,4,5,6]
assert solve([])==[]
assert solve([1,[2],3])==[1,2,3]
assert solve([[[1]],[[2,[3]]]])==[1,2,3]
assert solve([1,"x",[True]])==[1,"x",True]
print("OK")''',
        14: '''assert solve([2,7,11,15,3,6],9)==[(2,7),(3,6)]
assert solve([1,1,1,1],2)==[(1,1)]
assert solve([1,2],10)==[]
assert solve([0,0,0],0)==[(0,0)]
assert solve([-1,1,2,-2],0)==[(-1,1),(-2,2)]
print("OK")''',
        15: '''assert solve("{[()]}") is True
assert solve("{[(])}") is False
assert solve("abc") is True
assert solve("(") is False
assert solve("([{}])") is True
assert solve("a{b[c(d)]}e") is True
assert solve("]") is False
print("OK")''',
        16: '''assert solve([1,2,3,4,4,6])=={"missing":5,"repeating":4}
assert solve([1,1])=={"missing":2,"repeating":1}
assert solve([2,2,3])=={"missing":1,"repeating":2}
print("OK")''',
        17: '''calls={"n":0}
@retry(3)
def sometimes():
 calls["n"]+=1
 if calls["n"]<3: raise ValueError("temporary")
 return 7
assert sometimes()==7 and calls["n"]==3
calls2={"n":0}
@retry(3)
def always_fails():
 calls2["n"]+=1
 raise RuntimeError("failure")
try:
 always_fails()
 raise AssertionError("exception expected")
except RuntimeError:
 pass
assert calls2["n"]==3
calls3={"n":0}
@retry(1)
def succeeds():
 calls3["n"]+=1
 return "ok"
assert succeeds()=="ok" and calls3["n"]==1
print("OK")''',
        18: '''assert solve([-2,1,-3,4,-1,2,1,-5,4])==6
assert solve([-5,-2,-8])==-2
assert solve([3])==3
assert solve([0,-1,0])==0
assert solve([1,2,3])==6
print("OK")''',
        19: '''logs=["server1:SUCCESS","server2:FAIL","server1:FAIL","server2:FAIL","server3:FAIL","server2:FAIL","server1:FAIL"]
assert list(solve(logs).items())==[("server2",3),("server1",2)]
assert solve(["srv:SUCCESS"])=={}
assert list(solve(["a:FAIL","b:FAIL","a:FAIL","b:FAIL"]).items())==[("a",2),("b",2)]
assert solve([])=={}
print("OK")'''
    }
    return harnesses[index]

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method=='POST':
        user=request.form.get('username',''); password=request.form.get('password','')
        expected_user=os.environ.get('ADMIN_USERNAME','admin'); expected_pass=os.environ.get('ADMIN_PASSWORD','')
        if expected_pass and secrets.compare_digest(user,expected_user) and secrets.compare_digest(password,expected_pass):
            session['admin']=True; return redirect(url_for('admin_dashboard'))
        flash('Invalid credentials. Set ADMIN_USERNAME and ADMIN_PASSWORD in Render environment variables.')
    return render_template('admin_login.html')

@app.route('/admin/logout')
def admin_logout(): session.pop('admin',None); return redirect(url_for('admin_login'))

@app.route('/admin')
@admin_required
def admin_dashboard():
    con=db(); rows=con.execute('SELECT * FROM candidates ORDER BY started DESC').fetchall(); con.close()
    return render_template('admin.html',rows=rows)

@app.route('/admin/candidate/<int:candidate_id>')
@admin_required
def admin_candidate(candidate_id):
    con=db(); row=con.execute('SELECT * FROM candidates WHERE id=?',(candidate_id,)).fetchone(); subs=con.execute('SELECT * FROM submissions WHERE candidate_id=? ORDER BY question_no',(candidate_id,)).fetchall(); con.close()
    if not row: abort(404)
    return render_template('candidate.html',row=row,subs=subs)

@app.route('/health')
def health(): return {'status':'ok'}

if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=False)
