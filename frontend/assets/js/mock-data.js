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
