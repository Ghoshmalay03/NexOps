
import { useEffect, useState } from 'react'
import {
  Activity,
  AlertTriangle,
  ArrowDownRight,
  ArrowUpRight,
  Bell,
  Boxes,
  CheckCircle2,
  ChevronDown,
  CircleHelp,
  Cloud,
  GitBranch,
  LayoutDashboard,
  Menu,
  Network,
  Search,
  Server,
  Settings,
  ShieldCheck,
  Zap,
} from 'lucide-react'

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import { motion } from 'framer-motion'

import {
  getDashboardHealth,
  getInfrastructureMetrics,
  getKubernetesNodes,
  getKubernetesPods,
  getKubernetesDeployments,
  getKubernetesNamespaces,
  type InfrastructureMetrics,
  type KubernetesNode,
  type KubernetesPod,
  type KubernetesDeployment,
  type KubernetesNamespace,
} from './services/api'

import './App.css'

// SIDEBAR NAVIGATION

const navigation = [
  {
    title: 'WORKSPACE',
    items: [
      { label: 'Overview', icon: LayoutDashboard },
      { label: 'Infrastructure', icon: Server },
      { label: 'Kubernetes', icon: Boxes },
      { label: 'Monitoring', icon: Activity },
      { label: 'Alerts', icon: Bell, count: 3 },
    ],
  },
  {
    title: 'OPERATIONS',
    items: [
      { label: 'Automation', icon: Zap },
      { label: 'Terraform', icon: Cloud },
      { label: 'Configuration', icon: Settings },
      { label: 'CI / CD', icon: GitBranch },
    ],
  },
]

// DEMO CHART DATA
// Replace later with actual Prometheus metrics.

// PLATFORM SERVICES
// These are currently presentation data, not live health checks.

const services = [
  { name: 'Kubernetes', detail: 'Cluster orchestration', status: 'Operational' },
  { name: 'Prometheus', detail: 'Metrics collection', status: 'Operational' },
  { name: 'Grafana', detail: 'Monitoring dashboards', status: 'Operational' },
  { name: 'Nagios', detail: 'Infrastructure monitoring', status: 'Warning' },
  { name: 'Puppet', detail: 'Configuration management', status: 'Operational' },
]

// DEMO ALERTS

const alerts = [
  {
    title: 'High CPU utilization detected',
    description: 'Worker node · CPU usage above threshold',
    time: '8 minutes ago',
    level: 'warning',
  },
  {
    title: 'Puppet agent check pending',
    description: 'Server node-02 · Configuration status',
    time: '24 minutes ago',
    level: 'info',
  },
  {
    title: 'Deployment completed',
    description: 'API service · Kubernetes deployment',
    time: '42 minutes ago',
    level: 'success',
  },
]

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const [backendStatus, setBackendStatus] = useState('Checking...')
  const [lastChecked, setLastChecked] = useState('')
    // LIVE PROMETHEUS METRICS

  const [infrastructureMetrics, setInfrastructureMetrics] =
    useState<InfrastructureMetrics | null>(null)

  const [metricsHistory, setMetricsHistory] = useState<
    { time: string; cpu: number; memory: number }[]
  >([])

  const [metricsStatus, setMetricsStatus] = useState<
    'loading' | 'connected' | 'error'
  >('loading')

  // REAL KUBERNETES DATA

  const [clusterData, setClusterData] = useState({
    totalNodes: 0,
    readyNodes: 0,
    totalPods: 0,
    runningPods: 0,
    totalDeployments: 0,
    totalNamespaces: 0,
  })

  const [clusterDataStatus, setClusterDataStatus] = useState<
    'loading' | 'connected' | 'error'
  >('loading')

  // DETAILED KUBERNETES RESOURCES

  const [nodes, setNodes] = useState<KubernetesNode[]>([])
  const [pods, setPods] = useState<KubernetesPod[]>([])
  const [deployments, setDeployments] = useState<KubernetesDeployment[]>([])
  const [namespaces, setNamespaces] = useState<KubernetesNamespace[]>([])

  // BACKEND HEALTH CHECK

  useEffect(() => {
    let mounted = true

    const checkBackend = async () => {
      try {
        const health = await getDashboardHealth()

        if (mounted) {
          setBackendStatus(
            health.status === 'healthy' ? 'Connected' : 'Unavailable'
          )
          setLastChecked(new Date().toLocaleTimeString())
        }
      } catch {
        if (mounted) {
          setBackendStatus('Disconnected')
        }
      }
    }

    checkBackend()

    const interval = window.setInterval(checkBackend, 10000)

    return () => {
      mounted = false
      window.clearInterval(interval)
    }
  }, [])

  // LIVE KUBERNETES DATA
  // Refresh all four Kubernetes APIs every 15 seconds.

  useEffect(() => {
    let mounted = true

    const loadClusterData = async () => {
      try {
        const [nodes, pods, deployments, namespaces] =
          await Promise.all([
            getKubernetesNodes(),
            getKubernetesPods(),
            getKubernetesDeployments(),
            getKubernetesNamespaces(),
          ])

        if (!mounted) return

        setClusterData({
          totalNodes: nodes.total_nodes,

          readyNodes: nodes.nodes.filter(
            (node) => node.status === 'Ready'
          ).length,

          totalPods: pods.total_pods,

          runningPods: pods.pods.filter(
            (pod) => pod.status === 'Running'
          ).length,

          totalDeployments: deployments.total_deployments,

          totalNamespaces: namespaces.total_namespaces,
        })

setNodes(nodes.nodes)
setPods(pods.pods)
setDeployments(deployments.deployments)
setNamespaces(namespaces.namespaces)

        setClusterDataStatus('connected')
      } catch (error) {
        console.error('Kubernetes data fetch failed:', error)

        if (mounted) {
          setClusterDataStatus('error')
        }
      }
    }

    loadClusterData()

    const interval = window.setInterval(loadClusterData, 15000)

    return () => {
      mounted = false
      window.clearInterval(interval)
    }
  }, [])
  
    // LIVE PROMETHEUS DATA
  // Refresh CPU and memory metrics every 15 seconds.

  useEffect(() => {
    let mounted = true

    const loadInfrastructureMetrics = async () => {
      try {
        const data = await getInfrastructureMetrics()

        if (!mounted) return

        setInfrastructureMetrics(data)
        setMetricsStatus('connected')

        setMetricsHistory((previous) => [
          ...previous,
          {
            time: new Date().toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
              second: '2-digit',
            }),
            cpu: data.cpu.usage_percentage,
            memory: data.memory.usage_percentage,
          },
        ].slice(-20))
      } catch (error) {
        console.error('Prometheus metrics fetch failed:', error)

        if (mounted) {
          setMetricsStatus('error')
        }
      }
    }

    loadInfrastructureMetrics()

    const interval = window.setInterval(
      loadInfrastructureMetrics,
      15000
    )

    return () => {
      mounted = false
      window.clearInterval(interval)
    }
  }, [])

  const backendConnected = backendStatus === 'Connected'

  const clusterHealthy =
    clusterData.totalNodes > 0 &&
    clusterData.readyNodes === clusterData.totalNodes

  return (
    <div className="app-shell">

      {/* MOBILE SIDEBAR OVERLAY */}

      {sidebarOpen && (
        <button
          className="mobile-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* SIDEBAR */}

      <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>

        <div className="brand">
          <div className="brand-icon">
            <Network size={23} />
          </div>

          <div className="brand-copy">
            <h2>NEXOPS</h2>
            <span>INFRASTRUCTURE CLOUD</span>
          </div>
        </div>

        <div className="workspace-switch">
          <div className="workspace-avatar">P</div>

          <div className="workspace-copy">
            <strong>Production</strong>
            <span>Enterprise workspace</span>
          </div>

          <ChevronDown size={15} />
        </div>

        <nav className="sidebar-navigation">

          {navigation.map((group) => (
            <div className="nav-group" key={group.title}>

              <p className="nav-heading">{group.title}</p>

              {group.items.map((item) => {
                const Icon = item.icon
                const active = activePage === item.label

                return (
                  <button
                    key={item.label}
                    className={`nav-item ${active ? 'active' : ''}`}
                    onClick={() => {
                      setActivePage(item.label)
                      setSidebarOpen(false)
                    }}
                  >
                    <Icon size={18} strokeWidth={1.8} />

                    <span>{item.label}</span>

                    {item.count && (
                      <span className="nav-count">{item.count}</span>
                    )}
                  </button>
                )
              })}

            </div>
          ))}

        </nav>

        <div className="sidebar-bottom">

          <div className="help-card">
            <div className="help-icon">
              <CircleHelp size={18} />
            </div>

            <strong>Need assistance?</strong>

            <p>Explore platform documentation and support.</p>

            <button onClick={() => setActivePage('Help Center')}>
              Help center <ArrowUpRight size={14} />
            </button>
          </div>

          <div className="user-profile">
            <div className="user-avatar">RH</div>

            <div className="user-copy">
              <strong>Platform Admin</strong>
              <span>Administrator</span>
            </div>

            <Settings size={17} />
          </div>

        </div>
      </aside>

      {/* MAIN CONTENT */}

      <main className="main-area">

        {/* TOPBAR */}

        <header className="topbar">

          <div className="topbar-left">

            <button
              className="mobile-menu"
              aria-label="Open navigation"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={21} />
            </button>

            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-divider">/</span>
              <strong>{activePage}</strong>
            </div>

          </div>

          <div className="topbar-actions">

            <div className="search-box">
              <Search size={17} />
              <input placeholder="Search infrastructure..." />
              <kbd>⌘ K</kbd>
            </div>

            <button className="icon-button" aria-label="Notifications">
              <Bell size={19} />
              <span className="notification-dot" />
            </button>

            <div className="topbar-divider" />

            <div className="topbar-user">
              <div className="user-avatar">RH</div>
              <ChevronDown size={15} />
            </div>

          </div>
        </header>

        {/* DASHBOARD */}

<div className="dashboard-content">
  {activePage === 'Kubernetes' ? (
    <KubernetesPage
      nodes={nodes}
      pods={pods}
      deployments={deployments}
      namespaces={namespaces}
      status={clusterDataStatus}
      onRefresh={async () => {
        try {
          const [nodeData, podData, deploymentData, namespaceData] =
            await Promise.all([
              getKubernetesNodes(),
              getKubernetesPods(),
              getKubernetesDeployments(),
              getKubernetesNamespaces(),
            ])

          setNodes(nodeData.nodes)
          setPods(podData.pods)
          setDeployments(deploymentData.deployments)
          setNamespaces(namespaceData.namespaces)

          setClusterData({
            totalNodes: nodeData.total_nodes,
            readyNodes: nodeData.nodes.filter(
              (node) => node.status === 'Ready'
            ).length,
            totalPods: podData.total_pods,
            runningPods: podData.pods.filter(
              (pod) => pod.status === 'Running'
            ).length,
            totalDeployments: deploymentData.total_deployments,
            totalNamespaces: namespaceData.total_namespaces,
          })

          setClusterDataStatus('connected')
        } catch (error) {
          console.error('Kubernetes refresh failed:', error)
          setClusterDataStatus('error')
        }
      }}
    />
  ) : (
    <>
          {/* WELCOME */}

          <section className="welcome-section">

            <div>
              <div className="eyebrow">
                <span className="live-dot" />
                INFRASTRUCTURE CONTROL CENTER
              </div>

              <h1>Good afternoon, Admin <span>✦</span></h1>

              <p>
                Monitor your infrastructure, manage operations and maintain
                system reliability.
              </p>
            </div>

            <div className="welcome-actions">

              <button className="secondary-button">
                <Activity size={16} /> Activity log
              </button>

              <button className="primary-button">
                <Zap size={16} /> Quick actions
              </button>

            </div>
          </section>

          {/* BACKEND CONNECTION */}

          <section className="overview-banner">

            <div className="banner-icon">
              <ShieldCheck size={23} />
            </div>

            <div className="banner-copy">

              <strong>Infrastructure overview</strong>

              <span>
                {backendConnected
                  ? 'NEXOPS Management API is connected and responding successfully.'
                  : backendStatus === 'Checking...'
                    ? 'Checking connection to NEXOPS Management API...'
                    : 'Unable to reach the NEXOPS Management API. Check the backend service.'}
              </span>

              {lastChecked && (
                <small>Last successful check: {lastChecked}</small>
              )}

            </div>

            <span className="banner-status">

              <span
                className="live-dot"
                style={{
                  background:
                    backendConnected
                      ? '#35D49A'
                      : backendStatus === 'Checking...'
                        ? '#E6B65C'
                        : '#F16B75',
                }}
              />

              {backendStatus === 'Connected'
                ? 'CONNECTED'
                : backendStatus === 'Checking...'
                  ? 'CHECKING'
                  : 'DISCONNECTED'}

            </span>
          </section>

          {/* METRIC CARDS */}

          <section className="section-block">

            <div className="section-heading">

              <div>
                <h2>Infrastructure overview</h2>
                <p>Live Kubernetes cluster metrics</p>
              </div>

              <span className="period-selector">
                Auto refresh: 15 seconds
              </span>

            </div>

            <div className="metric-grid">

              <MetricCard
                label="Kubernetes nodes"
                value={
                  clusterDataStatus === 'loading'
                    ? '...'
                    : String(clusterData.totalNodes)
                }
                change="Live cluster data"
                description="Total cluster nodes"
                icon={Server}
                tone="blue"
                direction="up"
              />

              <MetricCard
                label="Running pods"
                value={
                  clusterDataStatus === 'loading'
                    ? '...'
                    : String(clusterData.runningPods)
                }
                change="Live cluster data"
                description="Currently running pods"
                icon={Boxes}
                tone="purple"
                direction="up"
              />

              <MetricCard
                label="Deployments"
                value={
                  clusterDataStatus === 'loading'
                    ? '...'
                    : String(clusterData.totalDeployments)
                }
                change="Live cluster data"
                description="Kubernetes deployments"
                icon={ShieldCheck}
                tone="green"
                direction="up"
              />

              <MetricCard
                label="Namespaces"
                value={
                  clusterDataStatus === 'loading'
                    ? '...'
                    : String(clusterData.totalNamespaces)
                }
                change="Live cluster data"
                description="Kubernetes namespaces"
                icon={AlertTriangle}
                tone="orange"
                direction="up"
              />
              <MetricCard
                label="CPU utilization"
                value={
                  infrastructureMetrics
                    ? `${infrastructureMetrics.cpu.usage_percentage.toFixed(2)}%`
                    : '--'
                }
                change={
                  infrastructureMetrics
                    ? `${infrastructureMetrics.cpu.usage_cores.toFixed(3)} cores used`
                    : 'Waiting for Prometheus'
                }
                description={
                  infrastructureMetrics
                    ? `Capacity: ${infrastructureMetrics.cpu.total_cores} cores`
                    : 'Live infrastructure metrics'
                }
                icon={Activity}
                tone="blue"
                direction="up"
              />

              <MetricCard
                label="Memory utilization"
                value={
                  infrastructureMetrics
                    ? `${infrastructureMetrics.memory.usage_percentage.toFixed(2)}%`
                    : '--'
                }
                change={
                  infrastructureMetrics
                    ? `${infrastructureMetrics.memory.usage_gib.toFixed(2)} GiB used`
                    : 'Waiting for Prometheus'
                }
                description={
                  infrastructureMetrics
                    ? `Capacity: ${infrastructureMetrics.memory.total_gib} GiB`
                    : 'Live infrastructure metrics'
                }
                icon={Server}
                tone="purple"
                direction="up"
              />
            </div>

            {clusterDataStatus === 'error' && (
              <p role="alert" style={{ color: '#F16B75', marginTop: 12 }}>
                Unable to retrieve Kubernetes data. Previous values, if any,
                are retained. Check the API connection.
              </p>
            )}

          </section>

          {/* ANALYTICS */}

          <section className="analytics-grid">

            {/* RESOURCE CHART */}

            <div className="panel chart-panel">

              <div className="panel-heading">

                <div>
                  <h3>Resource utilization</h3>
                  <p>
                    {metricsStatus === 'connected'
                    ? 'Live Prometheus infrastructure metrics'
                    : metricsStatus === 'loading'
                    ? 'Connecting to Prometheus...'
                    : 'Prometheus metrics unavailable'}
                    </p>
                </div>

                <span className="period-selector">
                  {metricsStatus === 'connected' ? 'Live · 15s' : 'Offline'}
                </span>

              </div>

              <div className="chart-legend">
                <span>
                  <i className="legend-dot cpu-dot" /> CPU usage
                </span>

                <span>
                  <i className="legend-dot memory-dot" /> Memory usage
                </span>
              </div>

              <div className="chart-container">

                <ResponsiveContainer width="100%" height="100%">

                  <AreaChart
                    data={metricsHistory}
                    margin={{ top: 10, right: 5, left: -20, bottom: 0 }}
                  >

                    <defs>

                      <linearGradient
                        id="cpuGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#4F8CFF"
                          stopOpacity={0.3}
                        />

                        <stop
                          offset="95%"
                          stopColor="#4F8CFF"
                          stopOpacity={0}
                        />
                      </linearGradient>

                      <linearGradient
                        id="memoryGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#A78BFA"
                          stopOpacity={0.22}
                        />

                        <stop
                          offset="95%"
                          stopColor="#A78BFA"
                          stopOpacity={0}
                        />
                      </linearGradient>

                    </defs>

                    <CartesianGrid
                      stroke="#263449"
                      strokeDasharray="4 5"
                      vertical={false}
                    />

                    <XAxis
                      dataKey="time"
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#8492A8', fontSize: 11 }}
                      dy={10}
                    />

                    <YAxis
                      axisLine={false}
                      tickLine={false}
                      tick={{ fill: '#8492A8', fontSize: 11 }}
                      tickFormatter={(value) => `${value}%`}
                    />

                    <Tooltip
                      contentStyle={{
                        background: '#172438',
                        border: '1px solid #33445D',
                        borderRadius: '10px',
                        color: '#fff',
                      }}
                      formatter={(value) => [`${value}%`]}
                    />

                    <Area
                      type="monotone"
                      dataKey="cpu"
                      stroke="#4F8CFF"
                      strokeWidth={2.5}
                      fill="url(#cpuGradient)"
                    />

                    <Area
                      type="monotone"
                      dataKey="memory"
                      stroke="#A78BFA"
                      strokeWidth={2.5}
                      fill="url(#memoryGradient)"
                    />

                  </AreaChart>

                </ResponsiveContainer>
              </div>

            </div>

            {/* CLUSTER HEALTH */}

            <div className="panel cluster-panel">

              <div className="panel-heading">

                <div>
                  <h3>Cluster health</h3>
                  <p>Kubernetes environment</p>
                </div>

                <span className="more-button">•••</span>

              </div>

              <div className="cluster-health">

                <div className="health-ring">

                  <div className="health-ring-inner">

                    <span>
                      {clusterDataStatus === 'loading'
                        ? '...'
                        : `${clusterData.readyNodes}/${clusterData.totalNodes}`}
                    </span>

                    <small>Nodes ready</small>

                  </div>
                </div>

                <div className="cluster-summary">

                  <strong>
                    {clusterDataStatus === 'loading'
                      ? 'Loading cluster...'
                      : clusterDataStatus === 'error'
                        ? 'Cluster data unavailable'
                        : clusterHealthy
                          ? 'All nodes operational'
                          : 'Cluster needs attention'}
                  </strong>

                  <span>
                    <i className="status-dot green" />
                    {clusterData.readyNodes} Ready
                  </span>

                  <span>
                    <i className="status-dot red" />
                    {Math.max(
                      0,
                      clusterData.totalNodes - clusterData.readyNodes
                    )} Not ready
                  </span>

                </div>

              </div>

              <div className="cluster-stats">

                <div>
                  <span>Namespaces</span>
                  <strong>
                    {String(clusterData.totalNamespaces).padStart(2, '0')}
                  </strong>
                </div>

                <div>
                  <span>Deployments</span>
                  <strong>
                    {String(clusterData.totalDeployments).padStart(2, '0')}
                  </strong>
                </div>

                <div>
                  <span>Running pods</span>
                  <strong>
                    {String(clusterData.runningPods).padStart(2, '0')}
                  </strong>
                </div>

              </div>

              {clusterDataStatus === 'error' && (
                <p role="alert" style={{ color: '#F16B75', marginTop: 12 }}>
                  Kubernetes data unavailable
                </p>
              )}

            </div>

          </section>

          {/* SERVICES AND ALERTS */}

          <section className="bottom-grid">

            {/* PLATFORM SERVICES */}

            <div className="panel services-panel">

              <div className="panel-heading">

                <div>
                  <h3>Platform services</h3>
                  <p>Connected infrastructure integrations</p>
                </div>

                <button className="text-button">
                  View all <ArrowUpRight size={14} />
                </button>

              </div>

              <div className="service-list">

                {services.map((service) => (

                  <div className="service-row" key={service.name}>

                    <div className="service-icon">

                      {service.name === 'Kubernetes' && <Boxes size={18} />}

                      {service.name === 'Prometheus' && <Activity size={18} />}

                      {service.name === 'Grafana' && <Activity size={18} />}

                      {service.name === 'Nagios' && <Bell size={18} />}

                      {service.name === 'Puppet' && <Settings size={18} />}

                    </div>

                    <div className="service-info">
                      <strong>{service.name}</strong>
                      <span>{service.detail}</span>
                    </div>

                    <span
                      className={`service-status ${
                        service.status === 'Warning' ? 'warning' : ''
                      }`}
                    >
                      <i
                        className={`status-dot ${
                          service.status === 'Warning' ? 'orange' : 'green'
                        }`}
                      />

                      {service.status}
                    </span>

                  </div>

                ))}

              </div>

            </div>

            {/* RECENT ACTIVITY */}

            <div className="panel alerts-panel">

              <div className="panel-heading">

                <div>
                  <h3>Recent activity</h3>
                  <p>Illustrative platform events</p>
                </div>

                <button className="text-button">
                  View all <ArrowUpRight size={14} />
                </button>

              </div>

              <div className="alert-list">

                {alerts.map((alert, index) => (

                  <motion.div
                    className="alert-row"
                    key={alert.title}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                  >

                    <div className={`alert-icon ${alert.level}`}>

                      {alert.level === 'warning' && (
                        <AlertTriangle size={17} />
                      )}

                      {alert.level === 'info' && (
                        <ArrowDownRight size={17} />
                      )}

                      {alert.level === 'success' && (
                        <CheckCircle2 size={17} />
                      )}

                    </div>

                    <div className="alert-info">
                      <strong>{alert.title}</strong>
                      <span>{alert.description}</span>
                      <small>{alert.time}</small>
                    </div>

                  </motion.div>

                ))}

              </div>

            </div>

          </section>

          {/* FOOTER */}

          <footer className="dashboard-footer">

            <span>© 2026 NEXOPS Infrastructure Platform</span>

            <span>
              Enterprise Operations Center <i /> Version 1.0.0
            </span>

          </footer>
        
            </>
  )}

        </div>

      </main>

    </div>
  )
}

// KUBERNETES MANAGEMENT PAGE

type KubernetesPageProps = {
  nodes: KubernetesNode[]
  pods: KubernetesPod[]
  deployments: KubernetesDeployment[]
  namespaces: KubernetesNamespace[]
  status: 'loading' | 'connected' | 'error'
  onRefresh: () => void
}

function KubernetesPage({
  nodes,
  pods,
  deployments,
  namespaces,
  status,
  onRefresh,
}: KubernetesPageProps) {
  const [selectedTab, setSelectedTab] = useState('Nodes')

  const tabs = ['Nodes', 'Pods', 'Deployments', 'Namespaces']

  return (
    <div className="kubernetes-page">

      <section className="welcome-section">
        <div>
          <div className="eyebrow">
            <span className="live-dot" />
            KUBERNETES CONTROL CENTER
          </div>

          <h1>Cluster management <span>✦</span></h1>

          <p>
            Monitor and inspect your Kubernetes infrastructure in real time.
          </p>
        </div>

        <button className="primary-button" onClick={onRefresh}>
          <Activity size={16} /> Refresh cluster
        </button>
      </section>

      <section className="metric-grid">
        <MetricCard
          label="Total nodes"
          value={String(nodes.length)}
          change="Live cluster data"
          description="Cluster machines"
          icon={Server}
          tone="blue"
          direction="up"
        />

        <MetricCard
          label="Running pods"
          value={String(pods.filter(p => p.status === 'Running').length)}
          change="Live cluster data"
          description={`${pods.length} total pods`}
          icon={Boxes}
          tone="purple"
          direction="up"
        />

        <MetricCard
          label="Deployments"
          value={String(deployments.length)}
          change="Live cluster data"
          description="Applications deployed"
          icon={ShieldCheck}
          tone="green"
          direction="up"
        />

        <MetricCard
          label="Namespaces"
          value={String(namespaces.length)}
          change="Live cluster data"
          description="Active namespaces"
          icon={Network}
          tone="orange"
          direction="up"
        />
      </section>

      <section className="panel" style={{ marginTop: 24, padding: 24 }}>

        <div className="panel-heading">
          <div>
            <h3>Kubernetes resources</h3>
            <p>Live information retrieved from your Minikube cluster</p>
          </div>

          <span className="period-selector">
            {status === 'connected'
              ? 'Connected'
              : status === 'loading'
                ? 'Loading...'
                : 'Connection error'}
          </span>
        </div>

        <div style={{
          display: 'flex',
          gap: 10,
          flexWrap: 'wrap',
          margin: '22px 0',
        }}>
          {tabs.map(tab => (
            <button
              key={tab}
              onClick={() => setSelectedTab(tab)}
              className={selectedTab === tab ? 'primary-button' : 'secondary-button'}
            >
              {tab}
            </button>
          ))}
        </div>

        <div style={{ overflowX: 'auto' }}>

          {selectedTab === 'Nodes' && (
            <table className="kubernetes-table">
              <thead>
                <tr>
                  <th>Node name</th>
                  <th>Status</th>
                  <th>CPU</th>
                  <th>Memory</th>
                  <th>Pod capacity</th>
                  <th>Version</th>
                </tr>
              </thead>
              <tbody>
                {nodes.map(node => (
                  <tr key={node.name}>
                    <td>{node.name}</td>
                    <td>{node.status}</td>
                    <td>{node.cpu}</td>
                    <td>{node.memory}</td>
                    <td>{node.pods_capacity}</td>
                    <td>{node.kubernetes_version}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {selectedTab === 'Pods' && (
            <table className="kubernetes-table">
              <thead>
                <tr>
                  <th>Pod name</th>
                  <th>Namespace</th>
                  <th>Status</th>
                  <th>Node</th>
                  <th>Pod IP</th>
                  <th>Restarts</th>
                </tr>
              </thead>
              <tbody>
                {pods.map(pod => (
                  <tr key={`${pod.namespace}-${pod.name}`}>
                    <td>{pod.name}</td>
                    <td>{pod.namespace}</td>
                    <td>{pod.status}</td>
                    <td>{pod.node_name}</td>
                    <td>{pod.pod_ip || '—'}</td>
                    <td>{pod.restart_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {selectedTab === 'Deployments' && (
            <table className="kubernetes-table">
              <thead>
                <tr>
                  <th>Deployment</th>
                  <th>Namespace</th>
                  <th>Desired</th>
                  <th>Ready</th>
                  <th>Available</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {deployments.map(deployment => (
                  <tr key={`${deployment.namespace}-${deployment.name}`}>
                    <td>{deployment.name}</td>
                    <td>{deployment.namespace}</td>
                    <td>{deployment.desired_replicas}</td>
                    <td>{deployment.ready_replicas}</td>
                    <td>{deployment.available_replicas}</td>
                    <td>{deployment.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {selectedTab === 'Namespaces' && (
            <table className="kubernetes-table">
              <thead>
                <tr>
                  <th>Namespace</th>
                  <th>Status</th>
                  <th>Created at</th>
                </tr>
              </thead>
              <tbody>
                {namespaces.map(namespace => (
                  <tr key={namespace.name}>
                    <td>{namespace.name}</td>
                    <td>{namespace.status}</td>
                    <td>
                      {namespace.created_at
                        ? new Date(namespace.created_at).toLocaleString()
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {status === 'loading' && (
            <p>Loading Kubernetes resources...</p>
          )}

          {status === 'error' && (
            <p role="alert">Unable to load Kubernetes resources. Check your API connection.</p>
          )}

          {status === 'connected' &&
            nodes.length === 0 &&
            pods.length === 0 &&
            deployments.length === 0 &&
            namespaces.length === 0 && (
              <p>No Kubernetes resources found.</p>
            )}

        </div>
      </section>
    </div>
  )
}
// METRIC CARD COMPONENT

type MetricCardProps = {
  label: string
  value: string
  change: string
  description: string
  icon: typeof Server
  tone: string
  direction: 'up' | 'down'
}

function MetricCard({
  label,
  value,
  change,
  description,
  icon: Icon,
  tone,
  direction,
}: MetricCardProps) {

  return (

    <motion.div
      className="metric-card"
      initial={{ opacity: 0, y: 15 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      whileHover={{ y: -3 }}
    >

      <div className="metric-top">

        <span>{label}</span>

        <div className={`metric-icon ${tone}`}>
          <Icon size={19} />
        </div>

      </div>

      <div className="metric-value">{value}</div>

      <div className="metric-bottom">

        <span className={`metric-change ${direction === 'down' ? 'negative' : ''}`}>

          {direction === 'up'
            ? <ArrowUpRight size={14} />
            : <ArrowDownRight size={14} />}

          {change}

        </span>

        <span>{description}</span>

      </div>

    </motion.div>
  )
}

export default App
