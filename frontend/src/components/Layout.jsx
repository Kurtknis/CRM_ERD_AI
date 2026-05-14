import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  HomeIcon,
  ShoppingCartIcon,
  CubeIcon,
  CurrencyDollarIcon,
  UsersIcon,
  TruckIcon,
  ChartBarIcon,
  ClipboardDocumentListIcon,
  ArrowRightOnRectangleIcon,
} from '@heroicons/react/24/outline';

const Layout = () => {
  const { user, logout, hasRole } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const navigation = [
    { name: 'Dashboard', href: '/', icon: HomeIcon, roles: ['admin', 'manager', 'cashier', 'finance', 'procurement'] },
    { name: 'POS / Sales', href: '/pos', icon: ShoppingCartIcon, roles: ['admin', 'cashier'] },
    { name: 'Inventory', href: '/inventory', icon: CubeIcon, roles: ['admin', 'manager', 'cashier', 'procurement'] },
    { name: 'Finance', href: '/finance', icon: CurrencyDollarIcon, roles: ['admin', 'finance'] },
    { name: 'Employees', href: '/employees', icon: UsersIcon, roles: ['admin', 'manager'] },
    { name: 'Procurement', href: '/procurement', icon: TruckIcon, roles: ['admin', 'manager', 'procurement'] },
    { name: 'Analytics', href: '/analytics', icon: ChartBarIcon, roles: ['admin', 'manager', 'finance'] },
    { name: 'Audit Logs', href: '/audit', icon: ClipboardDocumentListIcon, roles: ['admin'] },
  ];

  const filteredNavigation = navigation.filter(item => hasRole(item.roles));

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">
      <div className="fixed inset-y-0 left-0 z-40 hidden w-64 border-r border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-950 md:block">
        <div className="flex h-full flex-col">
          <div className="flex h-16 items-center border-b border-slate-200 px-6 dark:border-slate-800">
            <h1 className="text-xl font-semibold tracking-tight text-slate-950 dark:text-white">BurgerPOS</h1>
          </div>

          <div className="border-b border-slate-200 px-4 py-4 dark:border-slate-800">
            <div className="flex items-center">
              <div className="flex h-10 w-10 items-center justify-center rounded-full bg-slate-100 ring-1 ring-slate-200 dark:bg-slate-900 dark:ring-slate-800">
                <span className="font-semibold text-slate-700 dark:text-slate-200">
                  {user?.username?.charAt(0).toUpperCase()}
                </span>
              </div>
              <div className="ml-3">
                <p className="text-sm font-medium text-slate-900 dark:text-white">{user?.username}</p>
                <p className="text-xs capitalize text-slate-500 dark:text-slate-400">{user?.role}</p>
              </div>
            </div>
          </div>

          <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
            {filteredNavigation.map((item) => {
              const isActive = location.pathname === item.href;
              return (
                <Link
                  key={item.name}
                  to={item.href}
                  className={`flex items-center rounded-xl px-4 py-3 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-slate-950 text-white shadow-sm dark:bg-white dark:text-slate-950'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-950 dark:text-slate-300 dark:hover:bg-slate-900 dark:hover:text-white'
                  }`}
                >
                  <item.icon className="mr-3 h-5 w-5" />
                  {item.name}
                </Link>
              );
            })}
          </nav>

          <div className="border-t border-slate-200 p-4 dark:border-slate-800">
            <button
              onClick={handleLogout}
              className="flex w-full items-center rounded-xl px-4 py-3 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-950 dark:text-slate-300 dark:hover:bg-slate-900 dark:hover:text-white"
            >
              <ArrowRightOnRectangleIcon className="mr-3 h-5 w-5" />
              Logout
            </button>
          </div>
        </div>
      </div>

      <div className="md:pl-64">
        <div className="flex h-16 items-center border-b border-slate-200 bg-white px-5 dark:border-slate-800 dark:bg-slate-950 md:hidden">
          <h1 className="text-lg font-semibold text-slate-950 dark:text-white">BurgerPOS</h1>
        </div>
        <main className="p-5 md:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

export default Layout;
