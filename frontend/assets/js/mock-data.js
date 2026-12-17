/**
 * Development-only Mock Data Layer
 * Clearly separated from production API data (`api.js`).
 * All names, percentages, dates, and counts are illustrative sample data only.
 */

export const MOCK_CONFIG = {
  enabled: true, // Disable in production builds
  timezone: "Asia/Kolkata",
  institutionName: "Smart College"
};

export const MOCK_USERS = {
  student: {
    id: "STU-2026-001",
    name: "Aarav Sharma",
    role: "student",
    programme: "B.Tech Computer Science",
    semester: "Semester 4",
    batch: "CS-A",
    unreadNotifications: 2
  },
  teacher: {
    id: "TCH-2026-014",
    name: "Prof. Meera Nair",
    role: "teacher",
    department: "Computer Science",
    unreadNotifications: 3
  },
  admin: {
    id: "ADM-2026-001",
    name: "Dr. Rajesh Verma",
    role: "admin",
    title: "Super Admin",
    unreadNotifications: 1
  }
};

export const MOCK_SUMMARIES = {
  student: {
    overallPercentage: 86,
    attendedClasses: 43,
    absentClasses: 7,
    notMarkedClasses: 2,
    enrolledSubjects: 6
  },
  teacher: {
    totalStudents: 60,
    present: 52,
    absent: 5,
    notMarked: 3,
    attendancePercentage: 87
  },
  admin: {
    totalStudents: 1240,
    totalTeachers: 68,
    overallAttendance: 84,
    totalClasses: 24
  }
};

export const MOCK_STUDENT_DATA = {
  profile: {
    id: "STU-2026-001",
    rollNumber: "CS24-001",
    name: "Aarav Sharma",
    email: "aarav.sharma@smartcollege.edu",
    phone: "+91 98765 43210",
    programme: "B.Tech Computer Science",
    semester: "Semester 4",
    batch: "CS-A",
    academicYear: "2026-27"
  },
  semesters: [
    { value: "sem-4", label: "Semester 4 (Current)" },
    { value: "sem-3", label: "Semester 3" }
  ],
  subjects: [
    { value: "CS401", label: "CS401 — Data Structures & Algorithms" },
    { value: "CS402", label: "CS402 — Database Management Systems" },
    { value: "CS403", label: "CS403 — Operating Systems" },
    { value: "CS404", label: "CS404 — Computer Networks" },
    { value: "MA401", label: "MA401 — Discrete Mathematics" }
  ],
  todayTimetable: [
    {
      period: "Period 1",
      time: "09:00 AM - 09:55 AM",
      subjectCode: "CS401",
      subject: "Data Structures & Algorithms",
      teacher: "Prof. Meera Nair",
      room: "Room 302",
      status: "present"
    },
    {
      period: "Period 2",
      time: "10:05 AM - 11:00 AM",
      subjectCode: "CS402",
      subject: "Database Management Systems",
      teacher: "Dr. Vikram Joshi",
      room: "Lab 2",
      status: "present"
    },
    {
      period: "Period 3",
      time: "11:15 AM - 12:10 PM",
      subjectCode: "CS403",
      subject: "Operating Systems",
      teacher: "Prof. Ananya Rao",
      room: "Room 304",
      status: "cancelled",
      note: "Faculty workshop"
    },
    {
      period: "Period 4",
      time: "01:30 PM - 02:25 PM",
      subjectCode: "CS404",
      subject: "Computer Networks",
      teacher: "Prof. Karan Mehta",
      room: "Room 201",
      status: "not-marked"
    }
  ],
  weeklyTimetable: {
    Monday: [
      { time: "09:00 AM - 09:55 AM", subject: "Data Structures & Algorithms", teacher: "Prof. Meera Nair", room: "Room 302", status: "scheduled" },
      { time: "10:05 AM - 11:00 AM", subject: "Database Management Systems", teacher: "Dr. Vikram Joshi", room: "Lab 2", status: "scheduled" },
      { time: "11:15 AM - 12:10 PM", subject: "Discrete Mathematics", teacher: "Dr. S. Kulkarni", room: "Room 105", status: "scheduled" }
    ],
    Tuesday: [
      { time: "09:00 AM - 09:55 AM", subject: "Operating Systems", teacher: "Prof. Ananya Rao", room: "Room 304", status: "scheduled" },
      { time: "10:05 AM - 11:00 AM", subject: "Computer Networks", teacher: "Prof. Karan Mehta", room: "Room 201", status: "scheduled" }
    ],
    Wednesday: [
      { time: "09:00 AM - 09:55 AM", subject: "Data Structures & Algorithms", teacher: "Prof. Meera Nair", room: "Room 302", status: "scheduled" },
      { time: "11:15 AM - 12:10 PM", subject: "Database Management Systems", teacher: "Dr. Vikram Joshi", room: "Lab 2", status: "scheduled" }
    ],
    Thursday: [
      { time: "09:00 AM - 09:55 AM", subject: "Computer Networks", teacher: "Prof. Karan Mehta", room: "Room 201", status: "scheduled" },
      { time: "10:05 AM - 11:00 AM", subject: "Discrete Mathematics", teacher: "Dr. S. Kulkarni", room: "Room 105", status: "scheduled" }
    ],
    Friday: [
      { time: "09:00 AM - 09:55 AM", subject: "Data Structures & Algorithms", teacher: "Prof. Meera Nair", room: "Room 302", status: "present" },
      { time: "10:05 AM - 11:00 AM", subject: "Database Management Systems", teacher: "Dr. Vikram Joshi", room: "Lab 2", status: "present" },
      { time: "11:15 AM - 12:10 PM", subject: "Operating Systems", teacher: "Prof. Ananya Rao", room: "Room 304", status: "cancelled" }
    ],
    Saturday: [],
    Sunday: []
  },
  recentActivity: [
    {
      title: "Marked Present — CS402 Database Management Systems",
      timestamp: "Today, 10:08 AM IST",
      status: "present"
    },
    {
      title: "Class Not Conducted — CS403 Operating Systems (Faculty workshop)",
      timestamp: "Today, 11:15 AM IST",
      status: "cancelled"
    },
    {
      title: "Marked Present — CS401 Data Structures & Algorithms",
      timestamp: "Today, 09:04 AM IST",
      status: "present"
    },
    {
      title: "Marked Absent — CS404 Computer Networks",
      timestamp: "Yesterday, 01:35 PM IST",
      status: "absent"
    }
  ],
  attendanceRecords: [
    { date: "2026-12-11", month: "2026-12", semester: "sem-4", subjectCode: "CS401", subject: "Data Structures & Algorithms", period: "09:00 AM", teacher: "Prof. Meera Nair", status: "present" },
    { date: "2026-12-11", month: "2026-12", semester: "sem-4", subjectCode: "CS402", subject: "Database Management Systems", period: "10:05 AM", teacher: "Dr. Vikram Joshi", status: "present" },
    { date: "2026-12-11", month: "2026-12", semester: "sem-4", subjectCode: "CS403", subject: "Operating Systems", period: "11:15 AM", teacher: "Prof. Ananya Rao", status: "not-conducted" },
    { date: "2026-12-10", month: "2026-12", semester: "sem-4", subjectCode: "CS404", subject: "Computer Networks", period: "01:30 PM", teacher: "Prof. Karan Mehta", status: "absent" },
    { date: "2026-12-10", month: "2026-12", semester: "sem-4", subjectCode: "MA401", subject: "Discrete Mathematics", period: "10:05 AM", teacher: "Dr. S. Kulkarni", status: "present" },
    { date: "2026-12-09", month: "2026-12", semester: "sem-4", subjectCode: "CS401", subject: "Data Structures & Algorithms", period: "09:00 AM", teacher: "Prof. Meera Nair", status: "present" },
    { date: "2026-12-08", month: "2026-12", semester: "sem-4", subjectCode: "CS402", subject: "Database Management Systems", period: "10:05 AM", teacher: "Dr. Vikram Joshi", status: "present" },
    { date: "2026-12-07", month: "2026-12", semester: "sem-4", subjectCode: "CS403", subject: "Operating Systems", period: "09:00 AM", teacher: "Prof. Ananya Rao", status: "absent" },
    { date: "2026-11-28", month: "2026-11", semester: "sem-4", subjectCode: "MA401", subject: "Discrete Mathematics", period: "11:15 AM", teacher: "Dr. S. Kulkarni", status: "present" },
    { date: "2026-11-26", month: "2026-11", semester: "sem-4", subjectCode: "CS404", subject: "Computer Networks", period: "01:30 PM", teacher: "Prof. Karan Mehta", status: "present" }
  ],
  subjectSummaries: [
    { subjectCode: "CS401", subject: "Data Structures & Algorithms", conducted: 14, present: 13, absent: 1, cancelled: 0, percentage: 93 },
    { subjectCode: "CS402", subject: "Database Management Systems", conducted: 12, present: 11, absent: 1, cancelled: 1, percentage: 92 },
    { subjectCode: "CS403", subject: "Operating Systems", conducted: 10, present: 7, absent: 3, cancelled: 2, percentage: 70 },
    { subjectCode: "CS404", subject: "Computer Networks", conducted: 8, present: 7, absent: 1, cancelled: 0, percentage: 88 },
    { subjectCode: "MA401", subject: "Discrete Mathematics", conducted: 6, present: 5, absent: 1, cancelled: 0, percentage: 83 }
  ]
};

export const MOCK_TEACHER_DATA = {
  profile: {
    id: "TCH-2026-014",
    employeeCode: "FAC-CS-014",
    name: "Prof. Meera Nair",
    designation: "Associate Professor",
    department: "Computer Science & Engineering",
    email: "meera.nair@smartcollege.edu",
    phone: "+91 98450 11223",
    assignedSubjects: "CS401 — Data Structures & Algorithms, CS401L — DSA Lab, CS602 — Compiler Design"
  },
  semesters: [
    { value: "sem-4", label: "Semester 4 (Current)" },
    { value: "sem-6", label: "Semester 6" }
  ],
  subjects: [
    { value: "CS401", label: "CS401 — Data Structures & Algorithms" },
    { value: "CS401L", label: "CS401L — DSA Lab" },
    { value: "CS602", label: "CS602 — Compiler Design" }
  ],
  assignedClassIds: ["CS-A", "CS-B", "CS6-A"],
  classes: [
    {
      value: "CS-A",
      id: "CS-A",
      label: "B.Tech CSE • Semester 4 • Section A",
      className: "B.Tech CSE • Semester 4 • Section A",
      department: "Computer Science",
      programme: "B.Tech CSE",
      semester: "sem-4",
      semesterLabel: "Semester 4",
      section: "Section A",
      academicSession: "2026-27",
      subjectCode: "CS401 / CS401L",
      subject: "Data Structures & Algorithms"
    },
    {
      value: "CS-B",
      id: "CS-B",
      label: "B.Tech CSE • Semester 4 • Section B",
      className: "B.Tech CSE • Semester 4 • Section B",
      department: "Computer Science",
      programme: "B.Tech CSE",
      semester: "sem-4",
      semesterLabel: "Semester 4",
      section: "Section B",
      academicSession: "2026-27",
      subjectCode: "CS401",
      subject: "Data Structures & Algorithms"
    },
    {
      value: "CS6-A",
      id: "CS6-A",
      label: "B.Tech CSE • Semester 6 • Section A",
      className: "B.Tech CSE • Semester 6 • Section A",
      department: "Computer Science",
      programme: "B.Tech CSE",
      semester: "sem-6",
      semesterLabel: "Semester 6",
      section: "Section A",
      academicSession: "2026-27",
      subjectCode: "CS602",
      subject: "Compiler Design"
    }
  ],
  assignedSessions: [
    {
      id: "SES-20261211-P2",
      date: "2026-12-11",
      period: "Period 2",
      time: "10:05 AM - 11:00 AM",
      classId: "CS-B",
      className: "B.Tech CS • Sem 4 • Batch CS-B",
      semester: "sem-4",
      subjectCode: "CS401",
      subject: "Data Structures & Algorithms",
      room: "Room 304",
      sessionState: "in-progress",
      submittedAt: "",
      notConductedReason: ""
    },
    {
      id: "SES-20261211-P1",
      date: "2026-12-11",
      period: "Period 1",
      time: "09:00 AM - 09:55 AM",
      classId: "CS-A",
      className: "B.Tech CS • Sem 4 • Batch CS-A",
      semester: "sem-4",
      subjectCode: "CS401",
      subject: "Data Structures & Algorithms",
      room: "Room 302",
      sessionState: "submitted",
      submittedAt: "Today, 09:58 AM IST",
      notConductedReason: ""
    },
    {
      id: "SES-20261211-P3",
      date: "2026-12-11",
      period: "Period 3",
      time: "11:15 AM - 12:10 PM",
      classId: "CS6-A",
      className: "B.Tech CS • Sem 6 • Batch CS6-A",
      semester: "sem-6",
      subjectCode: "CS602",
      subject: "Compiler Design",
      room: "Room 401",
      sessionState: "not-conducted",
      submittedAt: "Today, 11:10 AM IST",
      notConductedReason: "Department accreditation audit briefing"
    },
    {
      id: "SES-20261211-P4",
      date: "2026-12-11",
      period: "Period 4",
      time: "01:30 PM - 02:25 PM",
      classId: "CS-A",
      className: "B.Tech CS • Sem 4 • Batch CS-A",
      semester: "sem-4",
      subjectCode: "CS401L",
      subject: "DSA Lab",
      room: "Lab 1",
      sessionState: "pending",
      submittedAt: "",
      notConductedReason: ""
    }
  ],
  weeklyTimetable: {
    Monday: [
      { sessionId: "SES-20261211-P1", time: "09:00 AM - 09:55 AM", subjectCode: "CS401", subject: "Data Structures & Algorithms", className: "Sem 4 • Batch CS-A", room: "Room 302", status: "submitted" },
      { sessionId: "SES-20261211-P2", time: "10:05 AM - 11:00 AM", subjectCode: "CS401", subject: "Data Structures & Algorithms", className: "Sem 4 • Batch CS-B", room: "Room 304", status: "in-progress" },
      { sessionId: "SES-20261211-P3", time: "11:15 AM - 12:10 PM", subjectCode: "CS602", subject: "Compiler Design", className: "Sem 6 • Batch CS6-A", room: "Room 401", status: "not-conducted" },
      { sessionId: "SES-20261211-P4", time: "01:30 PM - 02:25 PM", subjectCode: "CS401L", subject: "DSA Lab", className: "Sem 4 • Batch CS-A", room: "Lab 1", status: "pending" }
    ],
    Tuesday: [
      { sessionId: "SES-20261211-P2", time: "09:00 AM - 09:55 AM", subjectCode: "CS401", subject: "Data Structures & Algorithms", className: "Sem 4 • Batch CS-B", room: "Room 304", status: "scheduled" },
      { sessionId: "SES-20261211-P3", time: "11:15 AM - 12:10 PM", subjectCode: "CS602", subject: "Compiler Design", className: "Sem 6 • Batch CS6-A", room: "Room 401", status: "scheduled" }
    ],
    Wednesday: [
      { sessionId: "SES-20261211-P1", time: "09:00 AM - 09:55 AM", subjectCode: "CS401", subject: "Data Structures & Algorithms", className: "Sem 4 • Batch CS-A", room: "Room 302", status: "scheduled" },
      { sessionId: "SES-20261211-P4", time: "01:30 PM - 03:20 PM", subjectCode: "CS401L", subject: "DSA Lab", className: "Sem 4 • Batch CS-B", room: "Lab 1", status: "scheduled" }
    ],
    Thursday: [
      { sessionId: "SES-20261211-P2", time: "10:05 AM - 11:00 AM", subjectCode: "CS401", subject: "Data Structures & Algorithms", className: "Sem 4 • Batch CS-B", room: "Room 304", status: "scheduled" },
      { sessionId: "SES-20261211-P3", time: "11:15 AM - 12:10 PM", subjectCode: "CS602", subject: "Compiler Design", className: "Sem 6 • Batch CS6-A", room: "Room 401", status: "scheduled" }
    ],
    Friday: [
      { sessionId: "SES-20261211-P1", time: "09:00 AM - 09:55 AM", subjectCode: "CS401", subject: "Data Structures & Algorithms", className: "Sem 4 • Batch CS-A", room: "Room 302", status: "scheduled" },
      { sessionId: "SES-20261211-P4", time: "01:30 PM - 02:25 PM", subjectCode: "CS401L", subject: "DSA Lab", className: "Sem 4 • Batch CS-A", room: "Lab 1", status: "scheduled" }
    ],
    Saturday: [],
    Sunday: []
  },
  rosters: {
    "CS-A": [
      { id: "STU-2026-001", rollNumber: "CS24-001", name: "Aarav Sharma", batch: "CS-A", qrToken: "QR-7A1F-4920", overallPercentage: 93, status: "present" },
      { id: "STU-2026-002", rollNumber: "CS24-002", name: "Aditi Verma", batch: "CS-A", qrToken: "QR-3B9C-8142", overallPercentage: 89, status: "present" },
      { id: "STU-2026-003", rollNumber: "CS24-003", name: "Bhavesh Patel", batch: "CS-A", qrToken: "QR-5D4E-2091", overallPercentage: 76, status: "absent" },
      { id: "STU-2026-004", rollNumber: "CS24-004", name: "Charvi Nair", batch: "CS-A", qrToken: "QR-9E1A-6674", overallPercentage: 95, status: "present" },
      { id: "STU-2026-005", rollNumber: "CS24-005", name: "Devansh Kulkarni", batch: "CS-A", qrToken: "QR-2C8B-5530", overallPercentage: 84, status: "present" },
      { id: "STU-2026-006", rollNumber: "CS24-006", name: "Esha Iyer", batch: "CS-A", qrToken: "QR-6F2D-7719", overallPercentage: 91, status: "present" },
      { id: "STU-2026-007", rollNumber: "CS24-007", name: "Farhan Khan", batch: "CS-A", qrToken: "QR-1A5E-3308", overallPercentage: 72, status: "absent" },
      { id: "STU-2026-008", rollNumber: "CS24-008", name: "Gauri Deshmukh", batch: "CS-A", qrToken: "QR-4D7C-9921", overallPercentage: 88, status: "present" },
      { id: "STU-2026-009", rollNumber: "CS24-009", name: "Harshvardhan Rao", batch: "CS-A", qrToken: "QR-8E3A-1145", overallPercentage: 86, status: "present" },
      { id: "STU-2026-010", rollNumber: "CS24-010", name: "Ishita Banerjee", batch: "CS-A", qrToken: "QR-0B6F-4482", overallPercentage: 94, status: "present" },
      { id: "STU-2026-011", rollNumber: "CS24-011", name: "Kabir Malhotra", batch: "CS-A", qrToken: "QR-7C1D-8834", overallPercentage: 81, status: "present" },
      { id: "STU-2026-012", rollNumber: "CS24-012", name: "Lavanya Menon", batch: "CS-A", qrToken: "QR-5A9B-6207", overallPercentage: 90, status: "present" }
    ],
    "CS-B": [
      { id: "STU-2026-101", rollNumber: "CS24-101", name: "Manav Gupta", batch: "CS-B", qrToken: "QR-4F1A-1001", overallPercentage: 88, status: "present" },
      { id: "STU-2026-102", rollNumber: "CS24-102", name: "Nandini Reddy", batch: "CS-B", qrToken: "QR-9C2E-1002", overallPercentage: 92, status: "present" },
      { id: "STU-2026-103", rollNumber: "CS24-103", name: "Omkar Joshi", batch: "CS-B", qrToken: "QR-2E7B-1003", overallPercentage: 79, status: "not-marked" },
      { id: "STU-2026-104", rollNumber: "CS24-104", name: "Prachi Singh", batch: "CS-B", qrToken: "QR-6D8C-1004", overallPercentage: 85, status: "not-marked" },
      { id: "STU-2026-105", rollNumber: "CS24-105", name: "Rohan Das", batch: "CS-B", qrToken: "QR-1B4D-1005", overallPercentage: 74, status: "absent" },
      { id: "STU-2026-106", rollNumber: "CS24-106", name: "Sanya Kapoor", batch: "CS-B", qrToken: "QR-8A6E-1006", overallPercentage: 96, status: "present" },
      { id: "STU-2026-107", rollNumber: "CS24-107", name: "Tanmay Chatterjee", batch: "CS-B", qrToken: "QR-3C5F-1007", overallPercentage: 82, status: "not-marked" },
      { id: "STU-2026-108", rollNumber: "CS24-108", name: "Urvi Mehta", batch: "CS-B", qrToken: "QR-7D3A-1008", overallPercentage: 90, status: "present" },
      { id: "STU-2026-109", rollNumber: "CS24-109", name: "Varun Krishnan", batch: "CS-B", qrToken: "QR-5E9B-1009", overallPercentage: 87, status: "not-marked" },
      { id: "STU-2026-110", rollNumber: "CS24-110", name: "Zoya Siddiqui", batch: "CS-B", qrToken: "QR-0F2C-1010", overallPercentage: 91, status: "present" }
    ],
    "CS6-A": [
      { id: "STU-2025-001", rollNumber: "CS23-001", name: "Anirudh Sen", batch: "CS6-A", qrToken: "QR-6A1D-2001", overallPercentage: 89, status: "not-marked" },
      { id: "STU-2025-002", rollNumber: "CS23-002", name: "Diya Bose", batch: "CS6-A", qrToken: "QR-2B8F-2002", overallPercentage: 93, status: "not-marked" },
      { id: "STU-2025-003", rollNumber: "CS23-003", name: "Kshitij Tiwari", batch: "CS6-A", qrToken: "QR-8C4A-2003", overallPercentage: 77, status: "not-marked" },
      { id: "STU-2025-004", rollNumber: "CS23-004", name: "Meghna Hegde", batch: "CS6-A", qrToken: "QR-1D7E-2004", overallPercentage: 86, status: "not-marked" },
      { id: "STU-2025-005", rollNumber: "CS23-005", name: "Nikhil Bansal", batch: "CS6-A", qrToken: "QR-5E3C-2005", overallPercentage: 81, status: "not-marked" },
      { id: "STU-2025-006", rollNumber: "CS23-006", name: "Ritika Saxena", batch: "CS6-A", qrToken: "QR-9F6B-2006", overallPercentage: 95, status: "not-marked" }
    ]
  },
  recentActivity: [
    {
      title: "Submitted Period 1 — CS401 (Batch CS-A): 10 Present, 2 Absent",
      timestamp: "Today, 09:58 AM IST",
      status: "present"
    },
    {
      title: "Marked Not Conducted — CS602 (Batch CS6-A): Department accreditation audit briefing",
      timestamp: "Today, 11:10 AM IST",
      status: "not-conducted"
    },
    {
      title: "Correction Logged — CS24-005 changed from Absent to Present (Late lab entry)",
      timestamp: "Yesterday, 02:40 PM IST",
      status: "present"
    },
    {
      title: "Submitted Period 4 — CS401L (Batch CS-B): 9 Present, 1 Absent",
      timestamp: "Yesterday, 03:25 PM IST",
      status: "present"
    }
  ],
  correctionLog: [
    {
      timestamp: "2026-12-10 02:40 PM IST",
      sessionId: "SES-20261210-P4",
      studentRoll: "CS24-005",
      studentName: "Devansh Kulkarni",
      oldStatus: "Absent",
      newStatus: "Present",
      editor: "Prof. Meera Nair",
      reason: "Student arrived with valid HOD lab permission slip."
    }
  ],
  reportRecords: [
    { date: "2026-12-11", month: "2026-12", semester: "sem-4", subjectCode: "CS401", subject: "Data Structures & Algorithms", classId: "CS-A", total: 12, present: 10, absent: 2, sessionState: "Conducted", percentage: 83 },
    { date: "2026-12-11", month: "2026-12", semester: "sem-6", subjectCode: "CS602", subject: "Compiler Design", classId: "CS6-A", total: 6, present: 0, absent: 0, sessionState: "Not Conducted", percentage: null },
    { date: "2026-12-10", month: "2026-12", semester: "sem-4", subjectCode: "CS401L", subject: "DSA Lab", classId: "CS-B", total: 10, present: 9, absent: 1, sessionState: "Conducted", percentage: 90 },
    { date: "2026-12-09", month: "2026-12", semester: "sem-4", subjectCode: "CS401", subject: "Data Structures & Algorithms", classId: "CS-A", total: 12, present: 11, absent: 1, sessionState: "Conducted", percentage: 92 },
    { date: "2026-12-08", month: "2026-12", semester: "sem-4", subjectCode: "CS401", subject: "Data Structures & Algorithms", classId: "CS-B", total: 10, present: 8, absent: 2, sessionState: "Conducted", percentage: 80 },
    { date: "2026-11-28", month: "2026-11", semester: "sem-6", subjectCode: "CS602", subject: "Compiler Design", classId: "CS6-A", total: 6, present: 5, absent: 1, sessionState: "Conducted", percentage: 83 },
    { date: "2026-11-25", month: "2026-11", semester: "sem-4", subjectCode: "CS401L", subject: "DSA Lab", classId: "CS-A", total: 12, present: 11, absent: 1, sessionState: "Conducted", percentage: 92 }
  ]
};

export const MOCK_ADMIN_DATA = {
  overviewBreakdown: {
    present: 1042,
    absent: 148,
    notMarked: 50
  },
  trendByRange: {
    "7d": {
      labels: ["Mon", "Tue", "Wed", "Thu", "Fri", "Today"],
      attendance: [85, 87, 83, 86, 84, 88],
      presentRate: [85, 87, 83, 86, 84, 88]
    },
    "30d": {
      labels: ["Week 1", "Week 2", "Week 3", "Week 4"],
      attendance: [82, 84, 86, 85],
      presentRate: [82, 84, 86, 85]
    },
    semester: {
      labels: ["Aug", "Sep", "Oct", "Nov", "Dec"],
      attendance: [88, 86, 83, 84, 85],
      presentRate: [88, 86, 83, 84, 85]
    }
  },
  recentActivity: [
    {
      title: "Timetable Updated — CS401L (Batch CS-B) assigned to Lab 1",
      timestamp: "Today, 09:15 AM IST",
      status: "present"
    },
    {
      title: "Session Marked Not Conducted — CS602 (Batch CS6-A): Accreditation briefing",
      timestamp: "Today, 11:10 AM IST",
      status: "not-conducted"
    },
    {
      title: "Holiday Added — Winter Convocation Day (2026-12-22)",
      timestamp: "Yesterday, 04:20 PM IST",
      status: "cancelled"
    },
    {
      title: "New Student Enrolled — CS24-012 Lavanya Menon assigned to Batch CS-A",
      timestamp: "Yesterday, 11:05 AM IST",
      status: "present"
    }
  ],
  departments: [
    "Computer Science",
    "Information Technology",
    "Electronics",
    "Mathematics"
  ],
  programmes: [
    "B.Tech CSE",
    "B.Tech IT",
    "B.Tech ECE"
  ],
  sections: ["Section A", "Section B", "Section C"],
  academicSessions: ["2026-27", "2025-26", "2024-25"],
  students: [
    { id: "STU-2026-001", rollNumber: "CS24-001", name: "Aarav Sharma", email: "aarav.sharma@smartcollege.edu", phone: "+91 98765 43210", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", classId: "CS-A", academicSession: "2026-27", admissionDate: "2024-08-01", status: "Active" },
    { id: "STU-2026-002", rollNumber: "CS24-002", name: "Aditi Verma", email: "aditi.verma@smartcollege.edu", phone: "+91 98765 43211", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", classId: "CS-A", academicSession: "2026-27", admissionDate: "2024-08-01", status: "Active" },
    { id: "STU-2026-003", rollNumber: "CS24-003", name: "Bhavesh Patel", email: "bhavesh.patel@smartcollege.edu", phone: "+91 98765 43212", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", classId: "CS-A", academicSession: "2026-27", admissionDate: "2024-08-01", status: "Active" },
    { id: "STU-2026-004", rollNumber: "CS24-004", name: "Charvi Nair", email: "charvi.nair@smartcollege.edu", phone: "+91 98765 43213", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", classId: "CS-A", academicSession: "2026-27", admissionDate: "2024-08-02", status: "Active" },
    { id: "STU-2026-101", rollNumber: "CS24-101", name: "Manav Gupta", email: "manav.gupta@smartcollege.edu", phone: "+91 98765 43214", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section B", classId: "CS-B", academicSession: "2026-27", admissionDate: "2024-08-01", status: "Active" },
    { id: "STU-2026-102", rollNumber: "CS24-102", name: "Nandini Reddy", email: "nandini.reddy@smartcollege.edu", phone: "+91 98765 43215", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section B", classId: "CS-B", academicSession: "2026-27", admissionDate: "2024-08-02", status: "Active" },
    { id: "STU-2026-103", rollNumber: "CS24-103", name: "Omkar Joshi", email: "omkar.joshi@smartcollege.edu", phone: "+91 98765 43216", department: "Computer Science", program: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section B", classId: "CS-B", academicSession: "2026-27", admissionDate: "2024-08-03", status: "Active" },
    { id: "STU-2025-001", rollNumber: "CS23-001", name: "Anirudh Sen", email: "anirudh.sen@smartcollege.edu", phone: "+91 98765 43217", department: "Computer Science", program: "B.Tech CSE", semester: "sem-6", semesterLabel: "Semester 6", section: "Section A", classId: "CS6-A", academicSession: "2026-27", admissionDate: "2023-08-01", status: "Active" },
    { id: "STU-2025-002", rollNumber: "CS23-002", name: "Diya Bose", email: "diya.bose@smartcollege.edu", phone: "+91 98765 43218", department: "Computer Science", program: "B.Tech CSE", semester: "sem-6", semesterLabel: "Semester 6", section: "Section A", classId: "CS6-A", academicSession: "2026-27", admissionDate: "2023-08-01", status: "Active" },
    { id: "STU-2026-201", rollNumber: "EC24-001", name: "Rhea Kapoor", email: "rhea.kapoor@smartcollege.edu", phone: "+91 98765 43219", department: "Electronics", program: "B.Tech ECE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", classId: "EC-A", academicSession: "2026-27", admissionDate: "2024-08-01", status: "Active" },
    { id: "STU-2026-202", rollNumber: "EC24-002", name: "Siddharth Rao", email: "siddharth.rao@smartcollege.edu", phone: "+91 98765 43220", department: "Electronics", program: "B.Tech ECE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", classId: "EC-A", academicSession: "2026-27", admissionDate: "2024-08-03", status: "Inactive" }
  ],
  teachers: [
    { id: "TCH-2026-014", employeeCode: "FAC-CS-014", name: "Prof. Meera Nair", email: "meera.nair@smartcollege.edu", department: "Computer Science", designation: "Associate Professor", status: "Active" },
    { id: "TCH-2026-009", employeeCode: "FAC-CS-009", name: "Dr. Vikram Joshi", email: "vikram.joshi@smartcollege.edu", department: "Computer Science", designation: "Professor", status: "Active" },
    { id: "TCH-2026-018", employeeCode: "FAC-CS-018", name: "Prof. Ananya Rao", email: "ananya.rao@smartcollege.edu", department: "Computer Science", designation: "Assistant Professor", status: "Active" },
    { id: "TCH-2026-021", employeeCode: "FAC-CS-021", name: "Prof. Karan Mehta", email: "karan.mehta@smartcollege.edu", department: "Computer Science", designation: "Assistant Professor", status: "Active" },
    { id: "TCH-2026-004", employeeCode: "FAC-MA-004", name: "Dr. S. Kulkarni", email: "s.kulkarni@smartcollege.edu", department: "Mathematics", designation: "Professor", status: "Active" },
    { id: "TCH-2025-002", employeeCode: "FAC-EC-002", name: "Prof. Neha Deshmukh", email: "neha.deshmukh@smartcollege.edu", department: "Electronics", designation: "Assistant Professor", status: "Inactive" }
  ],
  classes: [
    { id: "CS-A", className: "B.Tech CSE • Semester 4 • Section A", department: "Computer Science", programme: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", batch: "CS-A", academicSession: "2026-27", capacity: 60, status: "Active" },
    { id: "CS-B", className: "B.Tech CSE • Semester 4 • Section B", department: "Computer Science", programme: "B.Tech CSE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section B", batch: "CS-B", academicSession: "2026-27", capacity: 60, status: "Active" },
    { id: "CS6-A", className: "B.Tech CSE • Semester 6 • Section A", department: "Computer Science", programme: "B.Tech CSE", semester: "sem-6", semesterLabel: "Semester 6", section: "Section A", batch: "CS6-A", academicSession: "2026-27", capacity: 55, status: "Active" },
    { id: "EC-A", className: "B.Tech ECE • Semester 4 • Section A", department: "Electronics", programme: "B.Tech ECE", semester: "sem-4", semesterLabel: "Semester 4", section: "Section A", batch: "EC-A", academicSession: "2026-27", capacity: 50, status: "Active" },
    { id: "CS2-B", className: "B.Tech CSE • Semester 2 • Section B", department: "Computer Science", programme: "B.Tech CSE", semester: "sem-2", semesterLabel: "Semester 2", section: "Section B", batch: "CS2-B", academicSession: "2026-27", capacity: 60, status: "Inactive" }
  ],
  semesters: [
    { id: "sem-1", code: "SEM-1", name: "Semester 1", academicYear: "2026-27", status: "Active" },
    { id: "sem-2", code: "SEM-2", name: "Semester 2", academicYear: "2026-27", status: "Active" },
    { id: "sem-3", code: "SEM-3", name: "Semester 3", academicYear: "2026-27", status: "Active" },
    { id: "sem-4", code: "SEM-4", name: "Semester 4", academicYear: "2026-27", status: "Active" },
    { id: "sem-5", code: "SEM-5", name: "Semester 5", academicYear: "2026-27", status: "Active" },
    { id: "sem-6", code: "SEM-6", name: "Semester 6", academicYear: "2026-27", status: "Active" }
  ],
  subjects: [
    { id: "SUB-CS401", code: "CS401", name: "Data Structures & Algorithms", semester: "sem-4", credits: 4, status: "Active" },
    { id: "SUB-CS402", code: "CS402", name: "Database Management Systems", semester: "sem-4", credits: 4, status: "Active" },
    { id: "SUB-CS403", code: "CS403", name: "Operating Systems", semester: "sem-4", credits: 3, status: "Active" },
    { id: "SUB-CS404", code: "CS404", name: "Computer Networks", semester: "sem-4", credits: 3, status: "Active" },
    { id: "SUB-MA401", code: "MA401", name: "Discrete Mathematics", semester: "sem-4", credits: 4, status: "Active" },
    { id: "SUB-CS602", code: "CS602", name: "Compiler Design", semester: "sem-6", credits: 4, status: "Active" }
  ],
  assignments: [
    { id: "ASN-001", teacherId: "TCH-2026-014", teacherName: "Prof. Meera Nair", classId: "CS-A", subjectCode: "CS401", subjectName: "Data Structures & Algorithms", status: "Active" },
    { id: "ASN-002", teacherId: "TCH-2026-014", teacherName: "Prof. Meera Nair", classId: "CS-B", subjectCode: "CS401", subjectName: "Data Structures & Algorithms", status: "Active" },
    { id: "ASN-003", teacherId: "TCH-2026-009", teacherName: "Dr. Vikram Joshi", classId: "CS-A", subjectCode: "CS402", subjectName: "Database Management Systems", status: "Active" },
    { id: "ASN-004", teacherId: "TCH-2026-018", teacherName: "Prof. Ananya Rao", classId: "CS-A", subjectCode: "CS403", subjectName: "Operating Systems", status: "Active" },
    { id: "ASN-005", teacherId: "TCH-2026-014", teacherName: "Prof. Meera Nair", classId: "CS6-A", subjectCode: "CS602", subjectName: "Compiler Design", status: "Active" }
  ],
  timetableSlots: [
    { id: "TT-001", classId: "CS-A", subjectCode: "CS401", teacherId: "TCH-2026-014", day: "Monday", startTime: "09:00", endTime: "09:55", room: "Room 302", status: "Active" },
    { id: "TT-002", classId: "CS-A", subjectCode: "CS402", teacherId: "TCH-2026-009", day: "Monday", startTime: "10:05", endTime: "11:00", room: "Lab 2", status: "Active" },
    { id: "TT-003", classId: "CS-B", subjectCode: "CS401", teacherId: "TCH-2026-014", day: "Monday", startTime: "10:05", endTime: "11:00", room: "Room 304", status: "Active" },
    { id: "TT-004", classId: "CS-A", subjectCode: "CS403", teacherId: "TCH-2026-018", day: "Tuesday", startTime: "09:00", endTime: "09:55", room: "Room 304", status: "Active" },
    { id: "TT-005", classId: "CS6-A", subjectCode: "CS602", teacherId: "TCH-2026-014", day: "Monday", startTime: "11:15", endTime: "12:10", room: "Room 401", status: "Active" }
  ],
  weekendSettings: {
    saturdayOff: true,
    sundayOff: true
  },
  holidays: [
    { id: "HOL-001", date: "2026-12-22", title: "Winter Convocation Day", type: "College Holiday", scope: "All Classes", note: "Annual convocation ceremony" },
    { id: "HOL-002", date: "2026-12-25", title: "Christmas Day", type: "Public Holiday", scope: "All Classes", note: "Gazetted institutional holiday" },
    { id: "HOL-003", date: "2026-12-19", title: "Extra Lab Makeup Saturday", type: "Working Exception", scope: "Batch CS-A", note: "Follows Monday lab timetable" }
  ],
  reportRecords: [
    { date: "2026-12-11", month: "2026-12", semester: "sem-4", classId: "CS-A", subjectCode: "CS401", subject: "Data Structures & Algorithms", teacherId: "TCH-2026-014", teacherName: "Prof. Meera Nair", studentName: "All Enrolled (CS-A)", total: 60, present: 52, absent: 8, sessionState: "Conducted", percentage: 87 },
    { date: "2026-12-11", month: "2026-12", semester: "sem-4", classId: "CS-A", subjectCode: "CS402", subject: "Database Management Systems", teacherId: "TCH-2026-009", teacherName: "Dr. Vikram Joshi", studentName: "All Enrolled (CS-A)", total: 60, present: 54, absent: 6, sessionState: "Conducted", percentage: 90 },
    { date: "2026-12-11", month: "2026-12", semester: "sem-6", classId: "CS6-A", subjectCode: "CS602", subject: "Compiler Design", teacherId: "TCH-2026-014", teacherName: "Prof. Meera Nair", studentName: "All Enrolled (CS6-A)", total: 55, present: 0, absent: 0, sessionState: "Not Conducted", percentage: null },
    { date: "2026-12-10", month: "2026-12", semester: "sem-4", classId: "CS-B", subjectCode: "CS401", subject: "Data Structures & Algorithms", teacherId: "TCH-2026-014", teacherName: "Prof. Meera Nair", studentName: "All Enrolled (CS-B)", total: 60, present: 49, absent: 11, sessionState: "Conducted", percentage: 82 },
    { date: "2026-12-09", month: "2026-12", semester: "sem-4", classId: "CS-A", subjectCode: "CS403", subject: "Operating Systems", teacherId: "TCH-2026-018", teacherName: "Prof. Ananya Rao", studentName: "All Enrolled (CS-A)", total: 60, present: 48, absent: 12, sessionState: "Conducted", percentage: 80 },
    { date: "2026-11-26", month: "2026-11", semester: "sem-4", classId: "EC-A", subjectCode: "CS404", subject: "Computer Networks", teacherId: "TCH-2026-021", teacherName: "Prof. Karan Mehta", studentName: "All Enrolled (EC-A)", total: 50, present: 44, absent: 6, sessionState: "Conducted", percentage: 88 }
  ],
  settings: {
    institutionName: "Smart College",
    timezone: "Asia/Kolkata",
    academicYear: "2026-27",
    minAttendancePct: 75,
    qrRotationSeconds: 30,
    allowLateCorrectionHours: 48,
    adminEmail: "admin@smartcollege.edu"
  }
};
