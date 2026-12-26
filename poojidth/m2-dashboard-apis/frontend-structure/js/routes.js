/*
 * LearnX frontend routes (M2-P01).
 * One place that knows the URL of every screen. Each screen lives in its
 * owner's folder; the backend serves those folders under /ui/...
 * Set ready: true when the screen's task is finished.
 */
export const ROUTES = {
  login:          { path: "/ui/student/login-ui/",                                 title: "Login",                 ready: true },
  styleguide:     { path: "/ui/design/styleguide.html",                            title: "Design System",         ready: true },

  // Teacher (Nandha: dashboards; Girishnath: monitoring and reports)
  teacherHome:    { path: "/ui/dashboards/teacher-dashboard-ui/",                  title: "Dashboard",             icon: "dashboard", ready: true },
  syllabusUpload: { path: "/ui/dashboards/syllabus-upload-ui/",                    title: "Syllabus Upload",       icon: "upload", ready: true },
  aiProgress:     { path: "/ui/dashboards/ai-progress-ui/",                        title: "AI Generation",         icon: "spark", ready: true },
  lessonReview:   { path: "/ui/dashboards/lesson-review-approval-ui/",             title: "Lesson Review",         icon: "review", ready: true },
  classPage:      { path: "/ui/dashboards/class-page-ui/",                         title: "Class",                 icon: "people", ready: true },
  logbook:        { path: "/ui/dashboards/logbook-ui/",                            title: "Logbook & Tasks",       icon: "file", ready: true },
  liveMonitoring: { path: "/ui/monitoring/live-monitoring-ui/",                    title: "Live Monitoring",       icon: "camera", ready: true },
  reports:        { path: "/ui/monitoring/reports-analytics-ui/",                  title: "Reports & Analytics",   icon: "chart", ready: true },

  // Student (Karthikeyan)
  studentHome:    { path: "/ui/student/student-dashboard/",                        title: "My Dashboard",          icon: "book", ready: true },
  lessonView:     { path: "/ui/student/student-lesson-view/",                      title: "Lesson View",           icon: "play", ready: true },

  // Admin (Nandha)
  adminHome:      { path: "/ui/dashboards/admin-device-status-ui/",                title: "Admin Console",         icon: "tools", ready: true },

  // Everybody
  library:        { path: "/ui/student/library-ui/",                               title: "Library",               icon: "book", ready: true },
};

/* Sidebar menu per role, in display order. */
export const NAV = {
  teacher: ["teacherHome", "syllabusUpload", "aiProgress", "lessonReview", "logbook", "liveMonitoring", "reports", "library"],
  student: ["studentHome", "lessonView", "library"],
  admin:   ["adminHome", "liveMonitoring", "reports", "library"],
};

/* First screen after login for each role. */
export const HOME = {
  teacher: "teacherHome",
  student: "studentHome",
  admin: "adminHome",
};

export function urlFor(name, params) {
  const route = ROUTES[name];
  if (!route) throw new Error(`Unknown route: ${name}`);
  if (!params) return route.path;
  return `${route.path}?${new URLSearchParams(params).toString()}`;
}
