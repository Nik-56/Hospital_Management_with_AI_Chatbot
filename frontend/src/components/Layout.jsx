import { Outlet, Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { 
  LogOut, LayoutDashboard, Users, UserPlus, 
  Calendar, Clock, HeartPulse, Search, User
} from 'lucide-react';
import ChatWidget from './ChatWidget';

const Layout = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const role = user?.role;

  const navLinks = {
    patient: [
      { name: 'Dashboard', path: '/patient/dashboard', icon: LayoutDashboard },
      { name: 'Search Doctors', path: '/patient/search-doctors', icon: Search },
      { name: 'My Appointments', path: '/patient/appointments', icon: Calendar },
      { name: 'History', path: '/patient/history', icon: Clock },
    ],
    doctor: [
      { name: 'Dashboard', path: '/doctor/dashboard', icon: LayoutDashboard },
      { name: 'Patient History', path: '/doctor/patient-history', icon: Users },
    ],
    admin: [
      { name: 'Dashboard', path: '/admin/dashboard', icon: LayoutDashboard },
      { name: 'Doctors', path: '/admin/doctors', icon: HeartPulse },
      { name: 'Receptionists', path: '/admin/receptionists', icon: UserPlus },
      { name: 'Patients', path: '/admin/patients', icon: Users },
      { name: 'Appointments', path: '/admin/appointments', icon: Calendar },
    ],
    receptionist: [
      { name: 'Appointments', path: '/receptionist/dashboard', icon: Calendar },
    ],
  };

  const links = role && navLinks[role] ? navLinks[role] : [];

  return (
    <div className="flex h-screen overflow-hidden bg-slate-900 text-slate-100">
      {/* Sidebar */}
      <aside className="w-64 glass-panel border-r border-slate-700/50 flex flex-col z-20">
        <div className="h-16 flex items-center px-6 border-b border-slate-700/50">
          <HeartPulse className="h-8 w-8 text-brand-500 mr-2" />
          <span className="font-bold text-xl tracking-tight bg-gradient-to-r from-brand-400 to-indigo-300 bg-clip-text text-transparent">HealthCare</span>
        </div>
        
        <nav className="flex-1 overflow-y-auto py-4">
          <ul className="space-y-1 px-3">
            {links.map((link) => {
              const Icon = link.icon;
              const isActive = location.pathname.startsWith(link.path);
              return (
                <li key={link.path}>
                  <Link
                    to={link.path}
                    className={`flex items-center px-3 py-2.5 rounded-lg transition-colors group ${
                      isActive 
                        ? 'bg-brand-600/20 text-brand-400 font-medium' 
                        : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
                    }`}
                  >
                    <Icon className={`h-5 w-5 mr-3 ${isActive ? 'text-brand-400' : 'text-slate-500 group-hover:text-slate-300'}`} />
                    {link.name}
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>

        <div className="p-4 border-t border-slate-700/50">
          <div className="flex items-center mb-4 px-2">
            <div className="bg-slate-800 p-2 rounded-full mr-3">
              <User className="h-5 w-5 text-slate-300" />
            </div>
            <div>
              <p className="text-sm font-medium text-slate-200 capitalize">{role}</p>
              <p className="text-xs text-slate-500">Logged in</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="flex items-center justify-center w-full py-2 px-4 rounded-lg text-sm text-red-400 hover:bg-red-500/10 transition-colors border border-transparent hover:border-red-500/20"
          >
            <LogOut className="h-4 w-4 mr-2" />
            Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col relative overflow-hidden bg-[radial-gradient(ellipse_at_top,_var(--tw-gradient-stops))] from-slate-900 via-slate-900 to-slate-950">
        <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-20 pointer-events-none mix-blend-overlay"></div>
        
        {/* Top Header Placeholder (optional) */}
        <header className="h-16 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md flex items-center justify-between px-6 z-10 shrink-0">
           <h2 className="text-lg font-semibold text-slate-200">
             {links.find(l => location.pathname.startsWith(l.path))?.name || 'Dashboard'}
           </h2>
        </header>

        {/* Scrollable Content */}
        <div className="flex-1 overflow-auto p-6 z-0">
          <div className="max-w-7xl mx-auto">
            <Outlet />
          </div>
        </div>
      </main>

      {/* Patient AI Chatbot Widget */}
      {role === 'patient' && <ChatWidget />}
    </div>
  );
};

export default Layout;
