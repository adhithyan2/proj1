import React, { Suspense, lazy } from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import Navbar from './components/Navbar';
import Sidebar from './components/Sidebar';
import ProtectedRoute from './components/ProtectedRoute';
import './assets/styles.css';
import './lasak/lasak.css';

// Route-level code-splitting (Increment 6): every page is a lazy chunk so
// the initial bundle carries only the shell (Navbar/Sidebar/ProtectedRoute).
// Auth behaviour is unchanged — ProtectedRoute still wraps lazy pages.
const Login = lazy(() => import('./pages/Login'));
const Register = lazy(() => import('./pages/Register'));
const ForgotPassword = lazy(() => import('./pages/ForgotPassword'));
const CollegeAdminLogin = lazy(() => import('./pages/college/CollegeAdminLogin'));
const CollegeAdminDashboard = lazy(() => import('./pages/college/CollegeAdminDashboard'));
const CollegeStudentAssessments = lazy(() => import('./pages/college/CollegeStudentAssessments'));
const AdminLogin = lazy(() => import('./pages/AdminLogin'));
const LasakDashboard = lazy(() => import('./lasak/pages/Dashboard'));
const LasakMap = lazy(() => import('./lasak/pages/Map'));
const LasakSearch = lazy(() => import('./lasak/pages/Search'));
const LasakProfile = lazy(() => import('./lasak/pages/Profile'));
const LasakTopicShell = lazy(() => import('./lasak/pages/TopicShell'));
const LasakActivityPage = lazy(() => import('./lasak/pages/ActivityPage'));
const LasakAssignments = lazy(() => import('./lasak/pages/Assignments').then((m) => ({ default: m.AssignmentsList })));
const LasakAssignmentDetail = lazy(() => import('./lasak/pages/Assignments').then((m) => ({ default: m.AssignmentDetail })));
const LasakStaff = lazy(() => import('./lasak/pages/Staff').then((m) => ({ default: m.StaffDashboard })));
const LasakStaffStudent = lazy(() => import('./lasak/pages/Staff').then((m) => ({ default: m.StaffStudentDetail })));
const LasakSimulator = lazy(() => import('./lasak/pages/Simulator').then((m) => ({ default: m.GoogleAdsSimulator })));
const LasakSimulatorResults = lazy(() => import('./lasak/pages/Simulator').then((m) => ({ default: m.GoogleAdsResults })));
const LasakBoss = lazy(() => import('./lasak/pages/Boss'));
const LasakTutor = lazy(() => import('./lasak/pages/Tutor'));
const LasakWorkflows = lazy(() => import('./lasak/pages/Workflows'));
const LasakPrompts = lazy(() => import('./lasak/pages/Prompts'));
const LasakAdmin = lazy(() => import('./lasak/pages/Admin'));
const LasakTrainer = lazy(() => import('./lasak/pages/Trainer'));
const LasakSimulations = lazy(() => import('./lasak/pages/Simulations').then((m) => ({ default: m.SimulationsHub })));
const LasakGenericSimulator = lazy(() => import('./lasak/pages/Simulations').then((m) => ({ default: m.GenericSimulator })));
const LasakGenericResults = lazy(() => import('./lasak/pages/Simulations').then((m) => ({ default: m.GenericSimulationResults })));
const LasakCapstone = lazy(() => import('./lasak/pages/Capstone').then((m) => ({ default: m.CapstoneWorkspace })));
const LasakStaffCapstone = lazy(() => import('./lasak/pages/Capstone').then((m) => ({ default: m.StaffCapstoneQueue })));
const LasakCertificates = lazy(() => import('./lasak/pages/Certificates').then((m) => ({ default: m.CertificatesPage })));
const LasakVerify = lazy(() => import('./lasak/pages/Certificates').then((m) => ({ default: m.VerifyCertificatePage })));
const LasakNotifications = lazy(() => import('./lasak/pages/Community').then((m) => ({ default: m.NotificationsCentre })));
const LasakLeaderboard = lazy(() => import('./lasak/pages/Community').then((m) => ({ default: m.LeaderboardPage })));
const QuizList = lazy(() => import('./pages/QuizList'));
const TakeQuiz = lazy(() => import('./pages/TakeQuiz'));
const QuizResult = lazy(() => import('./pages/QuizResult'));
const Report = lazy(() => import('./pages/Report'));
const StudyVideos = lazy(() => import('./pages/StudyVideos'));
const StudyVideoWatch = lazy(() => import('./pages/StudyVideoWatch'));
const AdminDashboard = lazy(() => import('./pages/AdminDashboard'));
const ManageStudents = lazy(() => import('./pages/ManageStudents'));
const StudentDetail = lazy(() => import('./pages/StudentDetail'));
const ManageQuizzes = lazy(() => import('./pages/ManageQuizzes'));
const ManageQuestions = lazy(() => import('./pages/ManageQuestions'));
const ManageCategories = lazy(() => import('./pages/ManageCategories'));
const ManageTopics = lazy(() => import('./pages/ManageTopics'));
const StudyVerseHome = lazy(() => import('./pages/studyverse/StudyVerseHome'));
const ImageToAnswer = lazy(() => import('./pages/studyverse/ImageToAnswer'));
const PdfQA = lazy(() => import('./pages/studyverse/PdfQA'));
const NotesGenerator = lazy(() => import('./pages/studyverse/NotesGenerator'));
const QuestionGenerator = lazy(() => import('./pages/studyverse/QuestionGenerator'));
const AssignmentGenerator = lazy(() => import('./pages/studyverse/AssignmentGenerator'));
const InterviewPreparation = lazy(() => import('./pages/studyverse/InterviewPreparation'));
const ResumeBuilder = lazy(() => import('./pages/studyverse/ResumeBuilder'));
const CodeExplainer = lazy(() => import('./pages/studyverse/CodeExplainer'));
const LanguageTranslator = lazy(() => import('./pages/studyverse/LanguageTranslator'));
const CommunicationCoach = lazy(() => import('./pages/communication-coach/CommunicationCoach'));
const CodeArena = lazy(() => import('./pages/codearena/CodeArena'));
const Recommendations = lazy(() => import('./pages/Recommendations'));
const Settings = lazy(() => import('./pages/Settings'));

function LasakLoadingFallback() {
  return (
    <div className="lasak-root" role="status" aria-label="Loading page"
      style={{ display: 'grid', placeItems: 'center', minHeight: '100vh', padding: '2rem' }}>
      <div style={{ width: 'min(560px, 100%)', display: 'grid', gap: '1rem' }}>
        <p style={{ fontFamily: '"Instrument Sans", system-ui, sans-serif', fontWeight: 700, fontSize: '1.25rem' }}>
          LASAK EDU
        </p>
        <div className="lasak-skeleton" style={{ height: '7rem' }} aria-hidden="true" />
        <div className="lasak-skeleton" style={{ height: '7rem' }} aria-hidden="true" />
        <span className="tw-sr-only">Loading page…</span>
      </div>
    </div>
  );
}

function StudentLayout({ children }) {
  return (
    <div className="student-shell" style={{ display: 'flex', minHeight: '100vh' }}>
      <Sidebar />
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minWidth: 0 }}>
        <div className="student-content" style={{ flex: 1, overflow: 'auto' }}>
          {children}
        </div>
      </div>
    </div>
  );
}

function App() {
  return (
    <Router future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <div className="app">
        <Suspense fallback={<LasakLoadingFallback />}>
        <Routes>
          <Route path="/login" element={<><Navbar /><Login /></>} />
          <Route path="/register" element={<><Navbar /><Register /></>} />
          <Route path="/forgot-password" element={<><Navbar /><ForgotPassword /></>} />
          <Route path="/college-admin/login" element={<CollegeAdminLogin />} />
          <Route path="/college-admin" element={<CollegeAdminDashboard />} />
          <Route path="/college-assessments" element={<ProtectedRoute><StudentLayout><CollegeStudentAssessments /></StudentLayout></ProtectedRoute>} />
          <Route path="/admin/login" element={<AdminLogin />} />
          <Route path="/dashboard" element={<ProtectedRoute><LasakDashboard /></ProtectedRoute>} />
          <Route path="/map" element={<ProtectedRoute><LasakMap /></ProtectedRoute>} />
          <Route path="/search" element={<ProtectedRoute><LasakSearch /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><LasakProfile /></ProtectedRoute>} />
          <Route path="/learn/:moduleId" element={<ProtectedRoute><LasakTopicShell /></ProtectedRoute>} />
          <Route path="/practice/:activityId" element={<ProtectedRoute><LasakActivityPage kind="practice" /></ProtectedRoute>} />
          <Route path="/challenge/:activityId" element={<ProtectedRoute><LasakActivityPage kind="challenge" /></ProtectedRoute>} />
          <Route path="/assignments" element={<ProtectedRoute><LasakAssignments /></ProtectedRoute>} />
          <Route path="/assignments/:assignmentId" element={<ProtectedRoute><LasakAssignmentDetail /></ProtectedRoute>} />
          <Route path="/staff" element={<ProtectedRoute><LasakStaff /></ProtectedRoute>} />
          <Route path="/staff/students/:studentId" element={<ProtectedRoute><LasakStaffStudent /></ProtectedRoute>} />
          <Route path="/simulate/google-ads" element={<ProtectedRoute><LasakSimulator /></ProtectedRoute>} />
          <Route path="/simulate/google-ads/results/:attemptId" element={<ProtectedRoute><LasakSimulatorResults /></ProtectedRoute>} />
          <Route path="/boss/:moduleId" element={<ProtectedRoute><LasakBoss /></ProtectedRoute>} />
          <Route path="/study-videos" element={<ProtectedRoute><StudentLayout><StudyVideos /></StudentLayout></ProtectedRoute>} />
          <Route path="/study-videos/watch/:videoId" element={<ProtectedRoute><StudentLayout><StudyVideoWatch /></StudentLayout></ProtectedRoute>} />
          <Route path="/videos" element={<ProtectedRoute><StudentLayout><StudyVideos /></StudentLayout></ProtectedRoute>} />
          <Route path="/quizzes" element={<ProtectedRoute><StudentLayout><QuizList /></StudentLayout></ProtectedRoute>} />
          {/* Assessment runs without the sidebar/navigation shell (full-screen mode) */}
          <Route path="/quiz/:id" element={<ProtectedRoute><TakeQuiz /></ProtectedRoute>} />
          <Route path="/quiz/result/:id" element={<ProtectedRoute><StudentLayout><QuizResult /></StudentLayout></ProtectedRoute>} />
          <Route path="/report" element={<ProtectedRoute><StudentLayout><Report /></StudentLayout></ProtectedRoute>} />
          <Route path="/tutor" element={<ProtectedRoute><LasakTutor /></ProtectedRoute>} />
          <Route path="/workflows" element={<ProtectedRoute><LasakWorkflows /></ProtectedRoute>} />
          <Route path="/prompts" element={<ProtectedRoute><LasakPrompts /></ProtectedRoute>} />
          <Route path="/lasak-admin" element={<ProtectedRoute><LasakAdmin /></ProtectedRoute>} />
          <Route path="/trainer" element={<ProtectedRoute><LasakTrainer /></ProtectedRoute>} />
          <Route path="/simulations" element={<ProtectedRoute><LasakSimulations /></ProtectedRoute>} />
          <Route path="/simulate/:slug" element={<ProtectedRoute><LasakGenericSimulator /></ProtectedRoute>} />
          <Route path="/simulate/:slug/results/:attemptId" element={<ProtectedRoute><LasakGenericResults /></ProtectedRoute>} />
          <Route path="/capstone" element={<ProtectedRoute><LasakCapstone /></ProtectedRoute>} />
          <Route path="/staff/capstone" element={<ProtectedRoute><LasakStaffCapstone /></ProtectedRoute>} />
          <Route path="/certificates" element={<ProtectedRoute><LasakCertificates /></ProtectedRoute>} />
          <Route path="/verify/:code" element={<LasakVerify />} />
          <Route path="/notifications" element={<ProtectedRoute><LasakNotifications /></ProtectedRoute>} />
          <Route path="/leaderboard" element={<ProtectedRoute><LasakLeaderboard /></ProtectedRoute>} />
          <Route path="/studyverse" element={<ProtectedRoute><StudentLayout><StudyVerseHome /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/image-answer" element={<ProtectedRoute><StudentLayout><ImageToAnswer /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/pdf-qa" element={<ProtectedRoute><StudentLayout><PdfQA /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/notes" element={<ProtectedRoute><StudentLayout><NotesGenerator /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/questions" element={<ProtectedRoute><StudentLayout><QuestionGenerator /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/planner" element={<ProtectedRoute><StudentLayout><AssignmentGenerator /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/flashcards" element={<ProtectedRoute><StudentLayout><InterviewPreparation /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/resume" element={<ProtectedRoute><StudentLayout><ResumeBuilder /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/code" element={<ProtectedRoute><StudentLayout><CodeExplainer /></StudentLayout></ProtectedRoute>} />
          <Route path="/studyverse/translate" element={<ProtectedRoute><StudentLayout><LanguageTranslator /></StudentLayout></ProtectedRoute>} />
          <Route path="/communication-coach" element={<ProtectedRoute><StudentLayout><CommunicationCoach /></StudentLayout></ProtectedRoute>} />
          <Route path="/codearena" element={<ProtectedRoute><StudentLayout><CodeArena /></StudentLayout></ProtectedRoute>} />
          <Route path="/recommendations" element={<ProtectedRoute><StudentLayout><Recommendations /></StudentLayout></ProtectedRoute>} />
          <Route path="/settings" element={<ProtectedRoute><StudentLayout><Settings /></StudentLayout></ProtectedRoute>} />
          <Route path="/admin/dashboard" element={<ProtectedRoute adminOnly><Navbar /><AdminDashboard /></ProtectedRoute>} />
          <Route path="/admin/students" element={<ProtectedRoute adminOnly><Navbar /><ManageStudents /></ProtectedRoute>} />
          <Route path="/admin/students/:id" element={<ProtectedRoute adminOnly><Navbar /><StudentDetail /></ProtectedRoute>} />
          <Route path="/admin/quizzes" element={<ProtectedRoute adminOnly><Navbar /><ManageQuizzes /></ProtectedRoute>} />
          <Route path="/admin/questions/:quizId" element={<ProtectedRoute adminOnly><Navbar /><ManageQuestions /></ProtectedRoute>} />
          <Route path="/admin/categories" element={<ProtectedRoute adminOnly><Navbar /><ManageCategories /></ProtectedRoute>} />
          <Route path="/admin/topics" element={<ProtectedRoute adminOnly><Navbar /><ManageTopics /></ProtectedRoute>} />
          <Route path="/" element={<Navigate to="/login" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
        </Suspense>
      </div>
    </Router>
  );
}

export default App;
