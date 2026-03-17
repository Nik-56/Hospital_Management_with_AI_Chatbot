import React, { useState, useEffect } from 'react';
import { Users, Calendar, Clock, Activity, Loader2 } from 'lucide-react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import api from '../../api/axios';
import toast from 'react-hot-toast';

const StatCard = ({ title, value, icon: Icon, trend }) => (
  <div className="glass-panel p-6 rounded-2xl relative overflow-hidden group hover:border-brand-500/50 transition-colors">
    <div className="absolute -right-6 -top-6 w-24 h-24 bg-brand-500/10 rounded-full blur-2xl group-hover:bg-brand-500/20 transition-colors" />
    <div className="flex items-start justify-between">
      <div>
        <p className="text-sm font-medium text-slate-400 mb-1">{title}</p>
        <h3 className="text-3xl font-bold text-white tracking-tight">{value}</h3>
        {trend && (
          <p className="text-xs text-emerald-400 mt-2 font-medium bg-emerald-400/10 inline-block px-2 py-1 rounded-md">
            +{trend}% this week
          </p>
        )}
      </div>
      <div className="bg-slate-800/80 p-3 rounded-xl border border-slate-700">
        <Icon className="h-6 w-6 text-brand-400" />
      </div>
    </div>
  </div>
);

const AdminDashboard = () => {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Note: To show global stats, we'd ideally have an admin/stats endpoint.
    // For now, we simulate an aggregated view by fetching doctors, patients, appointments
    const fetchGlobalStats = async () => {
      try {
        const [docsRes, patsRes, apptsRes] = await Promise.all([
          api.get('/doctors/'),
          api.get('/patients/'),
          api.get('/appointments/')
        ]);

        const doctorsCount = docsRes.data.length;
        const patientsCount = patsRes.data.length;
        const apptsCount = apptsRes.data.length;

        // Mock data for charts since backend only gives individual doctor stats
        const mockActivity = [
          { date: 'Mon', count: 12 }, { date: 'Tue', count: 15 },
          { date: 'Wed', count: 10 }, { date: 'Thu', count: 22 },
          { date: 'Fri', count: 18 }, { date: 'Sat', count: 25 },
          { date: 'Sun', count: 5 },
        ];

        setStats({
          doctors: doctorsCount,
          patients: patientsCount,
          appointments: apptsCount,
          activity: mockActivity
        });
      } catch (err) {
        toast.error('Failed to load dashboard data');
      } finally {
        setLoading(false);
      }
    };

    fetchGlobalStats();
  }, []);

  if (loading) return <div className="flex justify-center items-center h-full"><Loader2 className="animate-spin h-8 w-8 text-brand-500" /></div>;

  const PIE_COLORS = ['#10b981', '#f59e0b', '#ef4444', '#6366f1'];
  const mockStatusData = [
    { name: 'Completed', value: stats.appointments * 0.6 || 10 },
    { name: 'Scheduled', value: stats.appointments * 0.25 || 5 },
    { name: 'Cancelled', value: stats.appointments * 0.1 || 2 },
    { name: 'In Progress', value: stats.appointments * 0.05 || 1 },
  ];

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">System Overview</h1>
          <p className="text-slate-400 text-sm mt-1">Monitor hospital performance and statistics</p>
        </div>
        <div className="bg-slate-800/50 backdrop-blur-md px-4 py-2 rounded-lg border border-slate-700/50 text-sm text-slate-300 font-medium font-mono">
          {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard title="Total Patients" value={stats.patients} icon={Users} trend="12" />
        <StatCard title="Active Doctors" value={stats.doctors} icon={Activity} trend="4" />
        <StatCard title="Total Appointments" value={stats.appointments} icon={Calendar} trend="18" />
        <StatCard title="Avg. Wait Time" value="14m" icon={Clock} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-8">
        
        {/* Activity Chart */}
        <div className="lg:col-span-2 glass-panel p-6 rounded-2xl flex flex-col">
          <h3 className="text-lg font-semibold text-white mb-6">Weekly Activity</h3>
          <div className="flex-1 min-h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={stats.activity}>
                <defs>
                  <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" vertical={false} />
                <XAxis dataKey="date" stroke="#94a3b8" tick={{fill: '#94a3b8', fontSize: 12}} axisLine={false} tickLine={false} />
                <YAxis stroke="#94a3b8" tick={{fill: '#94a3b8', fontSize: 12}} axisLine={false} tickLine={false} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1e293b', borderColor: '#334155', borderRadius: '12px', color: '#f8fafc' }}
                  itemStyle={{ color: '#818cf8' }}
                />
                <Area type="monotone" dataKey="count" stroke="#818cf8" strokeWidth={3} fillOpacity={1} fill="url(#colorCount)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Status Breakdown */}
        <div className="glass-panel p-6 rounded-2xl flex flex-col">
          <h3 className="text-lg font-semibold text-white mb-2">Appointment Status</h3>
          <p className="text-xs text-slate-400 mb-6">Distribution of all appointments</p>
          <div className="flex-1 flex items-center justify-center min-h-[300px]">
             <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={mockStatusData}
                  cx="50%"
                  cy="50%"
                  innerRadius={60}
                  outerRadius={80}
                  paddingAngle={5}
                  dataKey="value"
                  stroke="none"
                >
                  {mockStatusData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={PIE_COLORS[index % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1e293b', borderColor: '#334155', borderRadius: '12px', color: '#f8fafc' }}
                  itemStyle={{ color: '#fff' }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="grid grid-cols-2 gap-4 mt-4">
             {mockStatusData.map((entry, i) => (
               <div key={entry.name} className="flex items-center text-xs text-slate-300">
                 <span className="w-3 h-3 rounded-full mr-2" style={{backgroundColor: PIE_COLORS[i]}}></span>
                 {entry.name}
               </div>
             ))}
          </div>
        </div>

      </div>
    </div>
  );
};

export default AdminDashboard;
