"""Exam registry, sample syllabus maps, seed questions and procedural generators.

IMPORTANT: syllabus maps below are *sample* maps for getting started. They are
not official. Always verify against the exam authority's current notification.
"""
import math
import random

# --------------------------------------------------------------------------
# Exams + syllabus (sample maps)
# --------------------------------------------------------------------------
def T(id, title, w=2, note="", gen=None):
    return {"id": id, "title": title, "weight": w, "note": note, "gen": gen}


EXAMS = {
    "gate_cs": {
        "name": "GATE – Computer Science",
        "category": "Competitive exam",
        "color": "blue",
        "variants": ["CS (Computer Science & IT)", "DA (Data Science & AI)"],
        "sections": [
            {"title": "Engineering Mathematics", "topics": [
                T("gcs.dm", "Discrete Mathematics", 3, "Sets, relations, functions, graphs and counting. Key facts: a set of n elements has 2^n subsets; a complete graph on n vertices has n(n-1)/2 edges; an equivalence relation is reflexive, symmetric and transitive."),
                T("gcs.prob", "Probability & Statistics", 2, "P(event) = favourable / total for equally likely outcomes. For independent events P(A and B) = P(A)P(B). Expected value E[X] = sum of x*P(x)."),
                T("gcs.la", "Linear Algebra", 2, "Determinant of [[a,b],[c,d]] is ad - bc. Rank = number of linearly independent rows. A square matrix is invertible iff its determinant is non-zero."),
            ]},
            {"title": "Core Computer Science", "topics": [
                T("gcs.dsa", "Data Structures", 3, "Stack = LIFO, queue = FIFO. A balanced BST has height O(log n). Inorder traversal of a BST visits keys in sorted order."),
                T("gcs.algo", "Algorithms", 3, "Binary search is O(log n). Merge sort is O(n log n) in every case. Master theorem solves recurrences like T(n) = aT(n/b) + f(n)."),
                T("gcs.os", "Operating Systems", 2, "Deadlock needs four conditions: mutual exclusion, hold and wait, no preemption, circular wait. Round Robin with a huge time quantum degenerates to FCFS."),
                T("gcs.dbms", "Databases (DBMS)", 2, "A primary key uniquely identifies a row and cannot be NULL. 3NF removes transitive dependencies of non-prime attributes on a key."),
                T("gcs.cn", "Computer Networks", 2, "TCP is connection-oriented and reliable; UDP is connectionless. IPv4 addresses are 32 bits."),
                T("gcs.coa", "Computer Organization", 2, "Caches reduce average memory access time by exploiting locality. A byte-addressable memory of 2^k bytes needs k address lines."),
                T("gcs.toc", "Theory of Computation", 2, "Regular languages = finite automata = regular expressions. {a^n b^n} is context-free but not regular (a finite automaton cannot count unboundedly)."),
            ]},
            {"title": "General Aptitude", "topics": [
                T("gcs.apt", "Quantitative Aptitude", 1, "Unitary method: find the cost of one unit first, then scale.", gen="ratio"),
            ]},
        ],
    },
    "cat": {
        "name": "CAT (MBA entrance)",
        "category": "Competitive exam",
        "color": "violet",
        "variants": ["All three sections", "Quant focus", "VARC focus", "DILR focus"],
        "sections": [
            {"title": "Quantitative Ability", "topics": [
                T("cat.percent", "Percentages", 3, "x% of y = x*y/100. Successive change of a% then b% = a + b + ab/100 (use signs).", gen="percent"),
                T("cat.ratio", "Ratio & Proportion", 3, "a:b splits a total T into T*a/(a+b) and T*b/(a+b). Chain ratios by making the common term equal.", gen="ratio"),
                T("cat.pl", "Profit, Loss & Discount", 3, "Profit% = (SP - CP)/CP * 100. Two successive discounts a% and b% equal a + b - ab/100 in total.", gen="profit"),
                T("cat.tw", "Time & Work", 2, "If A takes a days and B takes b days, together they take ab/(a+b) days. Think in work per day.", gen="timework"),
                T("cat.si", "Simple & Compound Interest", 2, "SI = PRT/100. CI for n years = P(1 + r/100)^n - P. For 2 years, CI - SI = P(r/100)^2.", gen="interest"),
                T("cat.avg", "Averages", 2, "Average = sum / count. Combined average = (n1*a1 + n2*a2)/(n1 + n2).", gen="average"),
                T("cat.tsd", "Time, Speed & Distance", 3, "Distance = speed * time. Average speed over equal distances at s1 and s2 is 2*s1*s2/(s1+s2). 1 km/h = 5/18 m/s.", gen="speed"),
                T("cat.alg", "Algebra", 3, "For ax^2+bx+c=0, sum of roots = -b/a and product = c/a. |x| = k means x = k or x = -k."),
                T("cat.ns", "Number Systems", 2, "Remainders: a number is divisible by 9 iff its digit sum is. LCM*HCF of two numbers = their product."),
            ]},
            {"title": "Verbal Ability & Reading Comprehension", "topics": [
                T("cat.rc", "Reading Comprehension", 3, "Find the main idea first, then eliminate options that are too extreme or outside the passage."),
                T("cat.va", "Verbal Ability", 2, "Check subject-verb agreement, tense consistency and parallel structure."),
            ]},
            {"title": "Data Interpretation & Logical Reasoning", "topics": [
                T("cat.lr", "Logical Reasoning", 3, "Convert statements to simple diagrams or tables; test each option against all given conditions."),
                T("cat.di", "Data Interpretation", 3, "Read the units and axes first, and avoid long exact calculations when approximation separates the options."),
            ]},
        ],
    },
    "jee_main": {
        "name": "JEE Main",
        "category": "Competitive exam",
        "color": "mint",
        "variants": ["B.E./B.Tech (Paper 1)", "B.Arch (Paper 2A)"],
        "sections": [
            {"title": "Physics", "topics": [
                T("jee.kin", "Kinematics", 3, "v = u + at; s = ut + at^2/2; v^2 = u^2 + 2as. For vertical throw, max height = u^2/2g."),
                T("jee.nlm", "Laws of Motion", 3, "F = ma. Weight = mg. Draw a free-body diagram before writing equations."),
                T("jee.elec", "Electrostatics", 3, "Coulomb force F = kq1q2/r^2, so doubling r divides the force by 4. Electric field is measured in N/C."),
            ]},
            {"title": "Chemistry", "topics": [
                T("jee.mole", "Mole Concept", 3, "moles = mass / molar mass; 1 mole = 6.022 x 10^23 particles."),
                T("jee.bond", "Chemical Bonding", 2, "Ionic bonds form by electron transfer (metal + non-metal). VSEPR theory predicts shape from electron pairs: CH4 is tetrahedral."),
                T("jee.org", "Organic Basics", 2, "Alkanes are CnH2n+2. Functional group decides reactivity: alcohol = -OH."),
            ]},
            {"title": "Mathematics", "topics": [
                T("jee.quad", "Quadratic Equations", 3, "Discriminant D = b^2 - 4ac. Roots are real and distinct if D > 0."),
                T("jee.calc", "Limits & Derivatives", 3, "d/dx x^n = n x^(n-1). lim x->0 sin(x)/x = 1."),
                T("jee.coord", "Coordinate Geometry", 3, "Distance = sqrt((x2-x1)^2 + (y2-y1)^2). Slope = (y2-y1)/(x2-x1)."),
            ]},
        ],
    },
    "neet": {
        "name": "NEET (UG)",
        "category": "Competitive exam",
        "color": "peach",
        "variants": ["NEET UG"],
        "sections": [
            {"title": "Biology", "topics": [
                T("neet.cell", "Cell Biology", 3, "Mitochondria produce ATP (the powerhouse). Ribosomes are the site of protein synthesis."),
                T("neet.gen", "Genetics", 3, "Monohybrid Tt x Tt gives a 3:1 phenotypic ratio (dominant:recessive). Human somatic cells have 46 chromosomes."),
                T("neet.hp", "Human Physiology", 3, "Insulin lowers blood glucose. The nephron is the functional unit of the kidney."),
                T("neet.eco", "Ecology", 2, "Producers start every food chain. Roughly 10% of energy passes from one trophic level to the next."),
            ]},
            {"title": "Physics", "topics": [
                T("neet.mech", "Work, Energy & Power", 3, "Work is measured in joules. KE = mv^2/2."),
            ]},
            {"title": "Chemistry", "topics": [
                T("neet.chem", "Basic Chemistry", 2, "Neutral water has pH 7 at 25 C. Atomic number = number of protons."),
            ]},
        ],
    },
    "upsc": {
        "name": "UPSC Civil Services (Prelims)",
        "category": "Competitive exam",
        "color": "butter",
        "variants": ["GS Paper I", "CSAT (Paper II)"],
        "sections": [
            {"title": "General Studies", "topics": [
                T("upsc.polity", "Indian Polity", 3, "Fundamental Rights are in Part III of the Constitution. The Vice-President is the ex-officio Chairman of the Rajya Sabha."),
                T("upsc.hist", "History", 3, "The Revolt of 1857 began at Meerut. The Indian National Congress was founded in 1885."),
                T("upsc.geo", "Geography", 3, "The Tropic of Cancer passes through 8 Indian states. Rajasthan is the largest state by area."),
                T("upsc.eco", "Economy", 3, "The RBI was established in 1935. The repo rate is the rate at which the RBI lends short-term to banks."),
                T("upsc.env", "Environment & Ecology", 2, "The Ramsar Convention protects wetlands. CFCs deplete the ozone layer."),
            ]},
            {"title": "CSAT", "topics": [
                T("upsc.csat", "Reasoning & Aptitude", 2, "Look for the pattern in differences or ratios in a series.", gen="percent"),
            ]},
        ],
    },
    "ssc_cgl": {
        "name": "SSC CGL",
        "category": "Competitive exam",
        "color": "blue",
        "variants": ["Tier 1", "Tier 2"],
        "sections": [
            {"title": "Quantitative Aptitude", "topics": [
                T("ssc.percent", "Percentage", 3, "x% of y = x*y/100.", gen="percent"),
                T("ssc.pl", "Profit & Loss", 3, "Profit% = (SP - CP)/CP * 100.", gen="profit"),
                T("ssc.tsd", "Speed, Time & Distance", 3, "Distance = speed * time.", gen="speed"),
                T("ssc.si", "Simple & Compound Interest", 2, "SI = PRT/100.", gen="interest"),
                T("ssc.avg", "Average", 2, "Average = sum / count.", gen="average"),
            ]},
            {"title": "Reasoning, GK & English", "topics": [
                T("ssc.reason", "General Intelligence & Reasoning", 3, "Spot the rule: odd-one-out, series, coding-decoding."),
                T("ssc.gk", "General Awareness", 2, "Revise static GK with a short daily recall habit."),
                T("ssc.eng", "English Comprehension", 3, "Vocabulary, synonyms/antonyms and error spotting."),
            ]},
        ],
    },
    "cuet": {
        "name": "CUET (UG)",
        "category": "Competitive exam",
        "color": "lilac",
        "variants": ["Humanities", "Science", "Commerce", "General"],
        "sections": [
            {"title": "Sections", "topics": [
                T("cuet.eng", "English Language", 3, "Focus on vocabulary, grammar and reading comprehension."),
                T("cuet.gt", "General Test", 3, "General knowledge and current affairs with logical reasoning."),
                T("cuet.math", "Mathematics (domain)", 3, "Percentages, sets and basic algebra.", gen="percent"),
            ]},
        ],
    },
    "university": {
        "name": "University / semester exam",
        "category": "University exam",
        "color": "mint",
        "variants": [],
        "sections": [],
        "custom": True,
    },
    "certification": {
        "name": "Professional certification",
        "category": "Professional certification",
        "color": "violet",
        "variants": [],
        "sections": [],
        "custom": True,
    },
    "custom": {
        "name": "My own goal",
        "category": "Custom goal",
        "color": "peach",
        "variants": [],
        "sections": [],
        "custom": True,
    },
}


def exam_public(eid):
    e = EXAMS[eid]
    return {
        "id": eid, "name": e["name"], "category": e["category"], "color": e["color"],
        "variants": e["variants"], "custom": bool(e.get("custom")),
        "topic_count": sum(len(s["topics"]) for s in e["sections"]),
        "status": "Custom – you define the topics" if e.get("custom") else "Sample map – verify with the official notification",
    }


# --------------------------------------------------------------------------
# Seed questions: (topic_id, difficulty 1-3, question, options, answer_index, explanation)
# --------------------------------------------------------------------------
Q = []


def q(topic, d, text, opts, ans, exp):
    Q.append((topic, d, text, opts, ans, exp))


# GATE CS
q("gcs.dm", 1, "How many edges does a complete graph on 6 vertices have?", ["12", "15", "30", "36"], 1, "Edges = C(6,2) = 6*5/2 = 15.")
q("gcs.dm", 1, "How many subsets does a set with 5 elements have?", ["10", "25", "32", "64"], 2, "Each element is in or out: 2^5 = 32.")
q("gcs.dm", 2, "A relation that is reflexive, symmetric and transitive is called a(n):", ["Partial order", "Equivalence relation", "Function", "Total order"], 1, "Reflexive + symmetric + transitive is the definition of an equivalence relation.")
q("gcs.prob", 1, "Two fair dice are rolled. What is the probability that the sum is 7?", ["1/12", "1/9", "1/6", "5/36"], 2, "6 of the 36 equally likely outcomes sum to 7: 6/36 = 1/6.")
q("gcs.prob", 2, "A and B are independent with P(A) = 0.4 and P(B) = 0.5. What is P(A or B)?", ["0.20", "0.70", "0.90", "0.45"], 1, "P(A or B) = 0.4 + 0.5 - 0.4*0.5 = 0.7.")
q("gcs.prob", 1, "What is the expected value of one roll of a fair six-sided die?", ["3", "3.5", "4", "6"], 1, "(1+2+3+4+5+6)/6 = 21/6 = 3.5.")
q("gcs.la", 1, "What is the determinant of the matrix [[2, 1], [1, 3]]?", ["5", "7", "6", "1"], 0, "ad - bc = 2*3 - 1*1 = 5.")
q("gcs.la", 1, "What is the rank of the 3x3 identity matrix?", ["1", "2", "3", "0"], 2, "All three rows are linearly independent, so the rank is 3.")
q("gcs.dsa", 1, "Which order of removal does a stack follow?", ["FIFO", "LIFO", "Random", "Priority"], 1, "A stack removes the most recently inserted element first: Last In, First Out.")
q("gcs.dsa", 2, "The inorder traversal of a binary search tree produces keys in:", ["Descending order", "Sorted ascending order", "Level order", "Random order"], 1, "Left, node, right on a BST visits keys in ascending order.")
q("gcs.dsa", 2, "What is the height of a balanced BST with n nodes?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"], 1, "Balancing halves the remaining nodes at each level, so height is O(log n).")
q("gcs.algo", 1, "What is the worst-case time complexity of binary search on a sorted array of n items?", ["O(n)", "O(log n)", "O(n log n)", "O(1)"], 1, "Each step halves the search range, giving O(log n).")
q("gcs.algo", 1, "What is the worst-case time complexity of merge sort?", ["O(n^2)", "O(n)", "O(n log n)", "O(log n)"], 2, "Merge sort splits in log n levels and merges n items per level.")
q("gcs.algo", 3, "The recurrence T(n) = 2T(n/2) + n solves to:", ["Theta(n)", "Theta(n log n)", "Theta(n^2)", "Theta(log n)"], 1, "Master theorem case 2: a=2, b=2, f(n)=n = n^(log_2 2), so T(n) = Theta(n log n).")
q("gcs.os", 2, "Which of these is NOT a necessary condition for deadlock?", ["Mutual exclusion", "Hold and wait", "Circular wait", "Preemption"], 3, "Deadlock requires NO preemption. Preemption being allowed would let the system break the deadlock.")
q("gcs.os", 2, "Round Robin scheduling with a very large time quantum behaves like:", ["SJF", "FCFS", "Priority scheduling", "Multilevel queue"], 1, "If the quantum exceeds every burst, each process runs to completion in arrival order: FCFS.")
q("gcs.dbms", 1, "Which statement about a primary key is true?", ["It may contain NULL", "It uniquely identifies each tuple", "A table can have two primary keys", "It must have exactly one attribute"], 1, "A primary key is unique and non-null; a table has one, and it can be composite.")
q("gcs.dbms", 2, "Third Normal Form (3NF) mainly removes:", ["Partial dependency on a key", "Transitive dependency of non-prime attributes on a key", "Multivalued attributes", "All redundancy"], 1, "3NF removes transitive dependencies of non-prime attributes on candidate keys.")
q("gcs.cn", 1, "Which protocol is connectionless?", ["TCP", "UDP", "FTP", "SMTP"], 1, "UDP sends datagrams without setting up a connection.")
q("gcs.cn", 1, "How many bits are in an IPv4 address?", ["16", "32", "64", "128"], 1, "IPv4 addresses are 32 bits (four octets).")
q("gcs.coa", 1, "What is the main purpose of a cache memory?", ["Increase disk size", "Reduce average memory access time", "Store the BIOS", "Increase CPU clock speed"], 1, "Caches keep frequently used data close to the CPU, lowering average access time.")
q("gcs.coa", 2, "How many address lines are needed for a byte-addressable 64 KB memory?", ["10", "16", "20", "64"], 1, "64 KB = 2^16 bytes, so 16 address lines.")
q("gcs.toc", 2, "The language {a^n b^n : n >= 0} is:", ["Regular", "Context-free but not regular", "Not context-free", "Finite"], 1, "A PDA can match counts with a stack; a DFA cannot count unboundedly.")
q("gcs.toc", 1, "Regular expressions have the same expressive power as:", ["Pushdown automata", "Finite automata", "Turing machines only", "Linear bounded automata"], 1, "Regular expressions and finite automata describe exactly the regular languages.")
q("gcs.apt", 1, "If 3 pens cost Rs 45, what is the cost of 5 pens?", ["Rs 60", "Rs 70", "Rs 75", "Rs 80"], 2, "One pen costs 15, so 5 pens cost 75.")

# CAT static
q("cat.alg", 2, "If x^2 - 5x + 6 = 0, what is the sum of its roots?", ["-5", "5", "6", "-6"], 1, "Sum of roots = -b/a = 5 (roots are 2 and 3).")
q("cat.alg", 2, "How many values of x satisfy |x - 3| = 4?", ["0", "1", "2", "4"], 2, "x - 3 = 4 or x - 3 = -4, so x = 7 or x = -1.")
q("cat.ns", 1, "What is the remainder when 2^10 is divided by 7?", ["1", "2", "4", "6"], 2, "2^3 = 8 = 1 (mod 7). 2^10 = (2^3)^3 * 2 = 1*2 = 2... check: 2^9 = 1, so 2^10 = 2 (mod 7).")
Q[-1] = ("cat.ns", 2, "What is the remainder when 2^10 is divided by 7?", ["1", "2", "4", "6"], 1, "2^3 = 8 = 1 (mod 7), so 2^9 = 1 and 2^10 = 2 (mod 7).")
q("cat.ns", 1, "The HCF of two numbers is 6 and their LCM is 36. If one number is 12, the other is:", ["12", "18", "24", "36"], 1, "HCF*LCM = product: 6*36 = 12*x, so x = 18.")
q("cat.rc", 2, "Passage: 'Cities that add trees and shaded walkways often see lower summer temperatures, because leaves cool the air as they release water.' Which is the main idea?", ["Trees are expensive to maintain", "Greenery can cool cities", "Summers are getting longer", "Walkways reduce traffic"], 1, "The passage links trees and shade to lower temperatures: greenery can cool cities.")
q("cat.rc", 3, "Passage: 'The study found a correlation between sleep and test scores, but the authors caution that it does not prove sleep causes higher scores.' The authors would most likely agree that:", ["Sleep has no effect on scores", "More data is needed before claiming causation", "Test scores cause better sleep", "Correlation always shows causation"], 1, "The authors warn against inferring causation from correlation alone.")
q("cat.va", 1, "Choose the correct sentence.", ["Each of the students have submitted the form.", "Each of the students has submitted the form.", "Each of the student have submitted the form.", "Each of the students are submitting the form."], 1, "'Each' is singular, so it takes 'has'.")
q("cat.va", 2, "Fill in the blank: 'Neither the manager nor the employees ___ aware of the change.'", ["was", "is", "were", "has been"], 2, "With neither/nor, the verb agrees with the nearer subject, 'employees' (plural): were.")
q("cat.lr", 2, "Five people A-E sit in a row. A is left of B, and B is left of C. Which must be true?", ["A is left of C", "C is left of A", "A is adjacent to B", "B is at the centre"], 0, "A < B < C in position, so A is left of C. The others are not forced.")
q("cat.lr", 2, "All roses are flowers. Some flowers fade quickly. Which conclusion definitely follows?", ["Some roses fade quickly", "All flowers are roses", "Roses are flowers", "No rose fades quickly"], 2, "Only 'Roses are flowers' is directly given. The rest need information not stated.")
q("cat.di", 2, "Sales were 80 in 2022 and 100 in 2023. What is the percentage growth?", ["20%", "25%", "30%", "125%"], 1, "(100-80)/80 = 25%.")
q("cat.di", 2, "A pie chart shows 25% of a Rs 2,000 budget spent on rent. How much is spent on rent?", ["Rs 250", "Rs 400", "Rs 500", "Rs 800"], 2, "25% of 2000 = 500.")

# JEE
q("jee.kin", 1, "A car starts from rest and accelerates uniformly at 2 m/s^2 for 5 s. Distance covered?", ["10 m", "25 m", "50 m", "5 m"], 1, "s = ut + at^2/2 = 0 + 0.5*2*25 = 25 m.")
q("jee.kin", 2, "A ball is thrown vertically up at 20 m/s (g = 10 m/s^2). Maximum height?", ["10 m", "20 m", "40 m", "2 m"], 1, "H = u^2/2g = 400/20 = 20 m.")
q("jee.nlm", 1, "A force of 10 N acts on a 2 kg mass. Its acceleration is:", ["20 m/s^2", "5 m/s^2", "0.2 m/s^2", "12 m/s^2"], 1, "a = F/m = 10/2 = 5 m/s^2.")
q("jee.nlm", 1, "Weight of a 5 kg mass (g = 10 m/s^2)?", ["5 N", "15 N", "50 N", "0.5 N"], 2, "W = mg = 5*10 = 50 N.")
q("jee.elec", 2, "If the distance between two point charges is doubled, the Coulomb force becomes:", ["Half", "One-fourth", "Double", "Four times"], 1, "F is proportional to 1/r^2, so doubling r gives 1/4 of the force.")
q("jee.elec", 1, "The SI unit of electric field is:", ["N/C", "C/N", "J/C^2", "V*m^2"], 0, "Field = force per unit charge = N/C (equivalently V/m).")
q("jee.mole", 1, "How many moles are in 36 g of water (molar mass 18 g/mol)?", ["1", "2", "3", "0.5"], 1, "36/18 = 2 mol.")
q("jee.mole", 1, "Avogadro's number is approximately:", ["6.022 x 10^23", "6.022 x 10^-23", "3.0 x 10^8", "9.8"], 0, "One mole contains 6.022 x 10^23 particles.")
q("jee.bond", 1, "What is the shape of a methane (CH4) molecule?", ["Linear", "Trigonal planar", "Tetrahedral", "Octahedral"], 2, "Four bond pairs and no lone pairs give a tetrahedral shape (109.5 degrees).")
q("jee.bond", 1, "The bond in NaCl is mainly:", ["Covalent", "Ionic", "Metallic", "Hydrogen"], 1, "Na transfers an electron to Cl, forming an ionic bond.")
q("jee.org", 1, "The general formula of alkanes is:", ["CnH2n", "CnH2n+2", "CnH2n-2", "CnHn"], 1, "Saturated acyclic hydrocarbons follow CnH2n+2.")
q("jee.org", 1, "Which functional group defines an alcohol?", ["-COOH", "-CHO", "-OH", "-NH2"], 2, "Alcohols contain a hydroxyl group (-OH) on a saturated carbon.")
q("jee.quad", 1, "The roots of x^2 - 5x + 6 = 0 are:", ["1 and 6", "2 and 3", "-2 and -3", "5 and 1"], 1, "(x-2)(x-3) = 0.")
q("jee.quad", 2, "For ax^2 + bx + c = 0 the discriminant is:", ["b^2 + 4ac", "b^2 - 4ac", "4ac - b^2", "a^2 - 4bc"], 1, "D = b^2 - 4ac decides the nature of the roots.")
q("jee.calc", 1, "d/dx (x^3) equals:", ["x^2", "3x^2", "3x", "x^4/4"], 1, "Power rule: n x^(n-1) = 3x^2.")
q("jee.calc", 1, "lim (x -> 0) sin(x)/x equals:", ["0", "1", "infinity", "Does not exist"], 1, "A standard limit equal to 1.")
q("jee.coord", 1, "Distance between (0, 0) and (3, 4):", ["5", "7", "12", "25"], 0, "sqrt(9 + 16) = 5.")
q("jee.coord", 1, "Slope of the line through (1, 2) and (3, 6):", ["1", "2", "3", "4"], 1, "(6-2)/(3-1) = 2.")

# NEET
q("neet.cell", 1, "Which organelle is known as the powerhouse of the cell?", ["Ribosome", "Mitochondrion", "Golgi body", "Lysosome"], 1, "Mitochondria generate most of the cell's ATP.")
q("neet.cell", 1, "Protein synthesis takes place at:", ["Ribosomes", "Nucleolus only", "Lysosomes", "Vacuoles"], 0, "Ribosomes translate mRNA into proteins.")
q("neet.gen", 2, "In a monohybrid cross Tt x Tt, the phenotypic ratio is:", ["1:1", "3:1", "9:3:3:1", "1:2:1"], 1, "TT, Tt, Tt show the dominant trait and tt the recessive: 3:1.")
q("neet.gen", 1, "How many chromosomes are in a normal human somatic cell?", ["23", "44", "46", "48"], 2, "Humans have 23 pairs = 46 chromosomes.")
q("neet.hp", 1, "Which hormone lowers blood glucose?", ["Glucagon", "Insulin", "Adrenaline", "Cortisol"], 1, "Insulin from the pancreas promotes glucose uptake.")
q("neet.hp", 1, "The functional unit of the kidney is the:", ["Neuron", "Nephron", "Alveolus", "Villus"], 1, "Each kidney contains about a million nephrons.")
q("neet.eco", 1, "In an ecosystem, primary producers are:", ["Herbivores", "Green plants", "Decomposers", "Carnivores"], 1, "Green plants fix energy by photosynthesis.")
q("neet.eco", 2, "According to the 10% law, how much energy passes to the next trophic level?", ["1%", "10%", "50%", "90%"], 1, "About 10% of energy is transferred; the rest is lost mainly as heat.")
q("neet.mech", 1, "The SI unit of work is:", ["Newton", "Joule", "Watt", "Pascal"], 1, "Work is force x distance: N*m = joule.")
q("neet.mech", 2, "Kinetic energy of a 2 kg body moving at 3 m/s:", ["3 J", "6 J", "9 J", "18 J"], 2, "KE = 0.5*2*9 = 9 J.")
q("neet.chem", 1, "The pH of pure water at 25 C is:", ["0", "7", "10", "14"], 1, "Neutral water has pH 7.")
q("neet.chem", 1, "The atomic number of carbon is:", ["4", "6", "8", "12"], 1, "Carbon has 6 protons.")

# UPSC
q("upsc.polity", 1, "Fundamental Rights are contained in which Part of the Indian Constitution?", ["Part II", "Part III", "Part IV", "Part V"], 1, "Part III (Articles 12-35).")
q("upsc.polity", 1, "Who is the ex-officio Chairman of the Rajya Sabha?", ["Prime Minister", "Speaker", "Vice-President", "President"], 2, "The Vice-President of India chairs the Rajya Sabha.")
q("upsc.hist", 1, "The Revolt of 1857 began at:", ["Delhi", "Meerut", "Kanpur", "Lucknow"], 1, "It began on 10 May 1857 at Meerut.")
q("upsc.hist", 1, "The Indian National Congress was founded in:", ["1857", "1885", "1905", "1919"], 1, "Founded in 1885 with A. O. Hume playing a key role.")
q("upsc.geo", 2, "Through how many Indian states does the Tropic of Cancer pass?", ["6", "7", "8", "9"], 2, "Gujarat, Rajasthan, MP, Chhattisgarh, Jharkhand, West Bengal, Tripura, Mizoram.")
q("upsc.geo", 1, "Which is the largest Indian state by area?", ["Madhya Pradesh", "Maharashtra", "Rajasthan", "Uttar Pradesh"], 2, "Rajasthan.")
q("upsc.eco", 1, "The Reserve Bank of India was established in:", ["1935", "1947", "1950", "1969"], 0, "Established on 1 April 1935.")
q("upsc.eco", 2, "The rate at which the RBI lends short-term funds to banks against securities is the:", ["Reverse repo rate", "Repo rate", "Bank rate", "CRR"], 1, "That is the repo rate.")
q("upsc.env", 1, "The Ramsar Convention is related to:", ["Wetlands", "Desertification", "Ozone", "Whaling"], 0, "It is the international treaty on the conservation of wetlands.")
q("upsc.env", 1, "Which substances are mainly responsible for ozone depletion?", ["CO2", "CFCs", "CH4", "SO2"], 1, "Chlorofluorocarbons release chlorine in the stratosphere.")
q("upsc.csat", 2, "Find the next number: 2, 6, 12, 20, 30, ?", ["40", "42", "44", "36"], 1, "Differences are 4, 6, 8, 10, so next difference is 12: 30 + 12 = 42.")
q("upsc.csat", 1, "If 40% of x is 80, then x equals:", ["32", "120", "200", "320"], 2, "x = 80/0.4 = 200.")

# SSC
q("ssc.reason", 1, "Odd one out: Apple, Mango, Potato, Banana", ["Apple", "Mango", "Potato", "Banana"], 2, "Potato is a vegetable; the rest are fruits.")
q("ssc.reason", 1, "Find the next number: 3, 6, 12, 24, ?", ["30", "36", "48", "42"], 2, "Each term doubles: 24 x 2 = 48.")
q("ssc.gk", 1, "What is the capital of Australia?", ["Sydney", "Melbourne", "Canberra", "Perth"], 2, "Canberra.")
q("ssc.gk", 1, "The national animal of India is:", ["Lion", "Tiger", "Elephant", "Leopard"], 1, "The Bengal tiger.")
q("ssc.eng", 1, "Synonym of 'brave':", ["Timid", "Courageous", "Lazy", "Angry"], 1, "Courageous means brave.")
q("ssc.eng", 1, "Antonym of 'ancient':", ["Old", "Modern", "Historic", "Aged"], 1, "Modern is the opposite of ancient.")

# CUET
q("cuet.eng", 1, "Choose the correct word: 'She is good ___ mathematics.'", ["in", "at", "on", "for"], 1, "The fixed phrase is 'good at'.")
q("cuet.eng", 1, "Synonym of 'rapid':", ["Slow", "Quick", "Quiet", "Weak"], 1, "Quick means rapid.")
q("cuet.gt", 1, "Who is the head of the Indian armed forces (Supreme Commander)?", ["Prime Minister", "Defence Minister", "President", "Chief Justice"], 2, "The President of India.")
q("cuet.gt", 1, "Which planet is called the Red Planet?", ["Venus", "Mars", "Jupiter", "Mercury"], 1, "Mars, because of iron oxide on its surface.")


# --------------------------------------------------------------------------
# Procedural generators (offline, unlimited)
# --------------------------------------------------------------------------
def _fmt(x):
    if isinstance(x, float):
        if abs(x - round(x)) < 1e-9:
            return str(int(round(x)))
        return ("%.2f" % x).rstrip("0").rstrip(".")
    return str(x)


def _mcq(rng, text, correct, wrongs, exp, unit="", prefix=""):
    seen = {_fmt(correct)}
    opts = [correct]
    for w in wrongs:
        if _fmt(w) not in seen and (not isinstance(w, (int, float)) or w > 0 or correct <= 0):
            seen.add(_fmt(w))
            opts.append(w)
    k = 1
    while len(opts) < 4:
        cand = correct + (k * (1 if k % 2 else -1)) * max(1, round(abs(correct) * 0.1))
        k += 1
        if _fmt(cand) not in seen and cand > 0:
            seen.add(_fmt(cand))
            opts.append(cand)
    opts = opts[:4]
    rng.shuffle(opts)
    idx = [i for i, o in enumerate(opts) if _fmt(o) == _fmt(correct)][0]
    return {"q": text, "options": [prefix + _fmt(o) + unit for o in opts], "answer": idx, "explanation": exp}


def g_percent(rng, d):
    if d == 1:
        p = rng.choice([5, 10, 12, 15, 20, 25, 30, 40, 60, 75])
        n = rng.choice([80, 120, 200, 240, 360, 400, 500, 640])
        c = p * n / 100
        return _mcq(rng, f"What is {p}% of {n}?", c, [c * 2, c + 10, c - 10, n - c], f"{p}% of {n} = {p}*{n}/100 = {_fmt(c)}.")
    if d == 2:
        p = rng.choice([10, 20, 25, 50])
        n = rng.choice([40, 80, 120, 200, 400, 800])
        v = n * (100 + p) / 100
        return _mcq(rng, f"A number increased by {p}% becomes {_fmt(v)}. What is the number?", n, [v - p, n + 10, v * 0.9, n * 2], f"Number * {100 + p}/100 = {_fmt(v)}, so number = {_fmt(v)}*100/{100 + p} = {n}.")
    a = rng.choice([10, 20, 25, 30, 40, 50])
    b = rng.choice([10, 20, 25, 30, 40])
    net = a - b - a * b / 100
    sign = "increase" if net > 0 else "decrease"
    return _mcq(rng, f"A price rises by {a}% and then falls by {b}%. What is the net percentage {'change' }? (answer as absolute value of the {sign})", abs(net), [abs(a - b), abs(net) + 2, a * b / 100, abs(net) - 3 if abs(net) > 3 else abs(net) + 5], f"Net = a - b - ab/100 = {a} - {b} - {_fmt(a * b / 100)} = {_fmt(net)}%.", unit="%")


def g_ratio(rng, d):
    if d == 1:
        a, b = rng.choice([(2, 3), (3, 5), (4, 5), (1, 4), (3, 7), (5, 7)])
        t = (a + b) * rng.choice([6, 8, 10, 12, 15])
        big = t * max(a, b) // (a + b)
        return _mcq(rng, f"Divide {t} in the ratio {a}:{b}. What is the larger part?", big, [t // 2, big + t // (a + b), t - big - 2, big - 2], f"Total parts = {a + b}; one part = {t // (a + b)}; larger = {max(a, b)} parts = {big}.")
    if d == 2:
        a, b, c, e = rng.choice([(2, 3, 4, 5), (3, 4, 2, 3), (1, 2, 3, 4), (5, 6, 2, 5)])
        num, den = a * c, b * e
        g = math.gcd(num, den)
        num //= g
        den //= g
        correct = f"{num}:{den}"
        wrongs = [f"{a * e}:{b * c}", f"{a + c}:{b + e}", f"{a * c + 1}:{b * e}", f"{den}:{num}"]
        opts = [correct]
        for w in wrongs:
            if w not in opts:
                opts.append(w)
        opts = opts[:4]
        while len(opts) < 4:
            opts.append(f"{num + len(opts)}:{den + 1}")
        rng.shuffle(opts)
        return {"q": f"A:B = {a}:{b} and B:C = {c}:{e}. What is A:C?", "options": opts, "answer": opts.index(correct), "explanation": f"A:C = ({a}*{c}):({b}*{e}) = {a * c}:{b * e} = {correct}."}
    s, df = rng.choice([(50, 10), (70, 10), (90, 30), (80, 20), (60, 20)])
    x, y = (s + df) // 2, (s - df) // 2
    g = math.gcd(x, y)
    correct = f"{x // g}:{y // g}"
    wrongs = [f"{y // g}:{x // g}", f"{(x // g) + 1}:{y // g}", f"{s}:{df}"]
    opts = [correct] + [w for w in wrongs if w != correct]
    while len(opts) < 4:
        opts.append(f"{x // g + len(opts)}:{y // g + 1}")
    opts = opts[:4]
    rng.shuffle(opts)
    return {"q": f"The sum of two numbers is {s} and their difference is {df}. What is the ratio of the larger to the smaller?", "options": opts, "answer": opts.index(correct), "explanation": f"Larger = ({s}+{df})/2 = {x}, smaller = ({s}-{df})/2 = {y}. Ratio = {correct}."}


def g_profit(rng, d):
    if d == 1:
        cp = rng.choice([200, 250, 400, 500, 800])
        p = rng.choice([10, 20, 25, 40])
        sp = cp * (100 + p) // 100
        return _mcq(rng, f"An article bought for Rs {cp} is sold for Rs {sp}. What is the profit percentage?", p, [p + 5, p - 5 if p > 5 else p + 10, (sp - cp) / sp * 100, p * 2], f"Profit = {sp} - {cp} = {sp - cp}; profit% = {sp - cp}/{cp}*100 = {p}%.", unit="%")
    if d == 2:
        m = rng.choice([500, 800, 1000, 1200, 2000])
        dis = rng.choice([10, 20, 25])
        sp = m * (100 - dis) / 100
        return _mcq(rng, f"An article marked at Rs {m} is sold at {dis}% discount. What is the selling price?", sp, [m - dis, m * dis / 100, sp + 50, m * (100 + dis) / 100], f"SP = {m} * (100-{dis})/100 = Rs {_fmt(sp)}.", prefix="Rs ")
    a, b = rng.choice([(10, 20), (20, 30), (10, 10), (20, 25), (30, 20)])
    tot = a + b - a * b / 100
    return _mcq(rng, f"Two successive discounts of {a}% and {b}% are equal to a single discount of:", tot, [a + b, tot + 2, abs(a - b) + 1, a * b / 100], f"Single discount = a + b - ab/100 = {a} + {b} - {_fmt(a * b / 100)} = {_fmt(tot)}%.", unit="%")


def g_timework(rng, d):
    pairs = [(10, 15, 6), (12, 6, 4), (20, 30, 12), (15, 10, 6), (30, 20, 12), (24, 8, 6), (9, 18, 6)]
    if d == 1:
        a, b, t = rng.choice(pairs)
        return _mcq(rng, f"A can finish a job in {a} days and B in {b} days. Working together, in how many days will they finish it?", t, [(a + b) / 2, a + b, t + 2, abs(a - b) or 3], f"Work per day = 1/{a} + 1/{b}; time = {a}*{b}/({a}+{b}) = {t} days.", unit=" days")
    if d == 2:
        a, b, t = rng.choice(pairs)
        return _mcq(rng, f"A and B together finish a job in {t} days. A alone takes {a} days. How many days does B alone take?", b, [a + t, b + 3, a - t if a > t else a + 2, t * 2], f"1/B = 1/{t} - 1/{a} = 1/{b}, so B takes {b} days.", unit=" days")
    a, b, c, t = rng.choice([(10, 15, 30, 5), (6, 12, 12, 3), (12, 24, 24, 6), (20, 30, 60, 10)])
    return _mcq(rng, f"A, B and C can do a job alone in {a}, {b} and {c} days. Working together, how many days do they take?", t, [t + 1, t + 2, (a + b + c) / 3, t * 2], f"Work per day = 1/{a} + 1/{b} + 1/{c} = 1/{t}, so {t} days.", unit=" days")


def g_interest(rng, d):
    if d == 1:
        p = rng.choice([1000, 2000, 5000, 8000])
        r = rng.choice([5, 8, 10, 12])
        t = rng.choice([2, 3, 4, 5])
        si = p * r * t / 100
        return _mcq(rng, f"What is the simple interest on Rs {p} at {r}% per annum for {t} years?", si, [si + p / 10, si * 2, p * r / 100, si - 50], f"SI = PRT/100 = {p}*{r}*{t}/100 = Rs {_fmt(si)}.", prefix="Rs ")
    if d == 2:
        p = rng.choice([1000, 2000, 5000, 10000])
        r = rng.choice([10, 20])
        ci = p * ((1 + r / 100) ** 2 - 1)
        return _mcq(rng, f"What is the compound interest on Rs {p} at {r}% per annum for 2 years (compounded annually)?", ci, [p * r * 2 / 100, ci + 100, ci - 50, ci * 1.2], f"Amount = {p}*(1+{r}/100)^2 = {_fmt(p * (1 + r / 100) ** 2)}; CI = amount - principal = Rs {_fmt(ci)}.", prefix="Rs ")
    p = rng.choice([5000, 10000, 20000])
    r = rng.choice([10, 20])
    diff = p * (r / 100) ** 2
    return _mcq(rng, f"What is the difference between compound and simple interest on Rs {p} at {r}% for 2 years?", diff, [diff * 2, diff / 2, p * r / 100, diff + 100], f"CI - SI (2 years) = P(r/100)^2 = {p}*({r}/100)^2 = Rs {_fmt(diff)}.", prefix="Rs ")


def g_average(rng, d):
    if d == 1:
        nums = [rng.randint(10, 60) for _ in range(5)]
        s = sum(nums)
        if s % 5:
            nums[0] += 5 - s % 5
            s = sum(nums)
        a = s // 5
        return _mcq(rng, f"What is the average of {', '.join(map(str, nums))}?", a, [a + 2, a - 3, max(nums), a + 5], f"Sum = {s}; average = {s}/5 = {a}.")
    if d == 2:
        a, b = rng.choice([(20, 18), (30, 28), (40, 36), (25, 23)])
        removed = 5 * a - 4 * b
        return _mcq(rng, f"The average of 5 numbers is {a}. When one number is removed, the average of the rest becomes {b}. What number was removed?", removed, [a - b, removed + 4, removed - 2, 4 * b - 4 * a + 20], f"Original sum = {5 * a}; remaining sum = {4 * b}; removed = {5 * a} - {4 * b} = {removed}.")
    n1, a1, n2, a2 = rng.choice([(20, 40, 30, 30), (10, 50, 40, 40), (30, 20, 20, 35), (15, 60, 10, 40)])
    c = (n1 * a1 + n2 * a2) / (n1 + n2)
    return _mcq(rng, f"A group of {n1} people has average age {a1} and another group of {n2} people has average age {a2}. What is the average age of all {n1 + n2} people?", c, [(a1 + a2) / 2, c + 2, c - 2, max(a1, a2)], f"Total = {n1}*{a1} + {n2}*{a2} = {n1 * a1 + n2 * a2}; average = {n1 * a1 + n2 * a2}/{n1 + n2} = {_fmt(c)}.")


def g_speed(rng, d):
    if d == 1:
        s = rng.choice([40, 50, 60, 72, 80])
        t = rng.choice([2, 3, 4, 5])
        dist = s * t
        return _mcq(rng, f"A car covers {dist} km at {s} km/h. How many hours does it take?", t, [t + 1, t * 2, dist / (s + 10), t - 1 if t > 1 else 6], f"Time = distance/speed = {dist}/{s} = {t} hours.", unit=" hours")
    if d == 2:
        s1, s2, avg = rng.choice([(40, 60, 48), (30, 60, 40), (20, 30, 24), (60, 90, 72), (50, 75, 60)])
        return _mcq(rng, f"A person goes to a place at {s1} km/h and returns the same route at {s2} km/h. What is the average speed for the whole trip?", avg, [(s1 + s2) / 2, avg + 3, avg - 3, s1 + 5], f"Equal distances: average speed = 2*{s1}*{s2}/({s1}+{s2}) = {avg} km/h.", unit=" km/h")
    v, t = rng.choice([(72, 20), (54, 15), (36, 10), (90, 25)])
    ms = v * 5 / 18
    length = int(ms * t)
    return _mcq(rng, f"A train {length} m long runs at {v} km/h. How many seconds does it take to cross a pole?", t, [t + 5, t * 2, length / v, t - 3 if t > 5 else t + 7], f"Speed = {v}*5/18 = {_fmt(ms)} m/s; time = {length}/{_fmt(ms)} = {t} s.", unit=" s")


GENERATORS = {
    "percent": g_percent, "ratio": g_ratio, "profit": g_profit, "timework": g_timework,
    "interest": g_interest, "average": g_average, "speed": g_speed,
}


def generate(gen_name, difficulty, seed=None):
    rng = random.Random(seed)
    d = max(1, min(3, int(difficulty)))
    return GENERATORS[gen_name](rng, d)


# --------------------------------------------------------------------------
# Puzzle Lab (signed on the server, no stored answers)
# --------------------------------------------------------------------------
def puzzle_sequence(rng, level=1):
    kind = rng.choice(["arith", "geo", "square", "alt", "fib"] if level > 1 else ["arith", "geo", "square"])
    if kind == "arith":
        a, d = rng.randint(2, 15), rng.randint(2, 9)
        seq = [a + d * i for i in range(6)]
    elif kind == "geo":
        a, r = rng.randint(1, 4), rng.choice([2, 3])
        seq = [a * r ** i for i in range(6)]
    elif kind == "square":
        s = rng.randint(1, 5)
        seq = [(s + i) ** 2 for i in range(6)]
    elif kind == "alt":
        a, b = rng.randint(2, 9), rng.randint(2, 6)
        seq = []
        v = a
        for i in range(6):
            seq.append(v)
            v = v + b if i % 2 == 0 else v * 2
    else:
        x, y = rng.randint(1, 4), rng.randint(2, 5)
        seq = [x, y]
        while len(seq) < 6:
            seq.append(seq[-1] + seq[-2])
    ans = seq[-1]
    shown = seq[:-1]
    opts = {ans}
    while len(opts) < 4:
        opts.add(max(1, ans + rng.choice([-1, 1]) * rng.randint(1, max(3, ans // 6))))
    opts = list(opts)
    rng.shuffle(opts)
    return {"prompt": " , ".join(map(str, shown)) + " , ?", "options": [str(o) for o in opts], "answer": opts.index(ans)}


def puzzle_math(rng, level=1):
    a, b = rng.randint(6, 12 + 6 * level), rng.randint(3, 9 + 4 * level)
    op = rng.choice(["+", "-", "x"])
    val = a + b if op == "+" else a - b if op == "-" else a * b
    opts = {val}
    while len(opts) < 4:
        opts.add(val + rng.choice([-10, -3, -2, -1, 1, 2, 3, 10]))
    opts = list(opts)
    rng.shuffle(opts)
    return {"prompt": f"{a} {op} {b} = ?", "options": [str(o) for o in opts], "answer": opts.index(val)}
