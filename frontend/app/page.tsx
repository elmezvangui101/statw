import Link from 'next/link';
import { ArrowRight, TrendingUp, BarChart3, Users, Target } from 'lucide-react';

export default function HomePage() {
  const currentSeason = 2024;

  return (
    <div className="bg-white">
      {/* Hero Section */}
      <section className="relative bg-gradient-to-br from-[#1D2951] via-[#1D2951] to-[#00B2A9] text-white overflow-hidden">
        <div className="absolute inset-0 opacity-10">
          <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48ZyBmaWxsPSJub25lIiBmaWxsLXJ1bGU9ImV2ZW5vZGQiPjxwYXRoIGQ9Ik0zNiAxOGMzLjMxNCAwIDYgMi42ODYgNiA2cy0yLjY4NiA2LTYgNi02LTIuNjg2LTYtNiAyLjY4Ni02IDYtNm0wIDJjMi4yMDkgMCA0IDEuNzkxIDQgNHMtMS43OTEgNC00IDQtNC0xLjc5MS00LTQgMS43OTEtNCA0LTR6IiBmaWxsPSIjZmZmIi8+PC9nPjwvc3ZnPg==')] opacity-20"></div>
        </div>
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 py-24 md:py-32">
          <div className="text-center">
            <h1 className="text-4xl md:text-6xl font-bold mb-6">
              The Advanced Stats Platform<br />
              <span className="text-[#FE5000]">the WNBA Deserves</span>
            </h1>
            <p className="text-xl md:text-2xl text-gray-300 mb-8 max-w-3xl mx-auto">
              Unique advanced metrics. Professional analytics. No limits.
            </p>
            <div className="flex flex-col sm:flex-row justify-center gap-4">
              <Link
                href="/compare"
                className="inline-flex items-center justify-center px-8 py-4 bg-[#FE5000] hover:bg-[#CC4000] text-white font-semibold rounded-lg transition-colors shadow-lg"
              >
                Compare Players Now
                <ArrowRight className="ml-2 h-5 w-5" />
              </Link>
              <Link
                href="/stats"
                className="inline-flex items-center justify-center px-8 py-4 bg-white/10 hover:bg-white/20 text-white font-semibold rounded-lg transition-colors backdrop-blur-sm border border-white/20"
              >
                View Stat Leaders
              </Link>
            </div>
            <p className="mt-6 text-sm text-gray-400">
              Free forever. No signup required.
            </p>
          </div>
        </div>
      </section>

      {/* Featured Stats */}
      <section className="py-16 bg-gray-50">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center mb-12">
            Stat of the Day
          </h2>
          <div className="bg-white rounded-xl shadow-lg p-8 max-w-3xl mx-auto">
            <div className="text-center">
              <div className="inline-flex items-center justify-center h-16 w-16 rounded-full bg-[#FE5000]/10 mb-4">
                <TrendingUp className="h-8 w-8 text-[#FE5000]" />
              </div>
              <h3 className="text-2xl font-bold text-gray-900 mb-2">
                Potential Assists Leader
              </h3>
              <p className="text-gray-600 mb-4">
                Track assists that should have been with our unique Potential Assists metric
              </p>
              <div className="font-mono text-5xl font-bold text-[#FE5000] mb-2">
                12.4
              </div>
              <p className="text-gray-600">
                per game average by league leader
              </p>
              <Link
                href="/stats"
                className="inline-flex items-center mt-6 text-[#FE5000] font-semibold hover:text-[#CC4000]"
              >
                View Full Leaderboard
                <ArrowRight className="ml-2 h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Features Grid */}
      <section className="py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center mb-12">
            Everything You Need
          </h2>
          <div className="grid md:grid-cols-3 gap-8">
            <div className="bg-white rounded-xl shadow-md p-6 hover:shadow-lg transition-shadow">
              <div className="inline-flex items-center justify-center h-12 w-12 rounded-lg bg-[#FE5000]/10 mb-4">
                <BarChart3 className="h-6 w-6 text-[#FE5000]" />
              </div>
              <h3 className="text-xl font-bold mb-2">Advanced Analytics</h3>
              <p className="text-gray-600 mb-4">
                Unique metrics like Potential Assists, Hockey Assists, Play Type Efficiency, and Shot Quality Index.
              </p>
              <Link
                href="/stats"
                className="text-[#FE5000] font-semibold hover:text-[#CC4000] inline-flex items-center"
              >
                Explore Metrics
                <ArrowRight className="ml-1 h-4 w-4" />
              </Link>
            </div>

            <div className="bg-white rounded-xl shadow-md p-6 hover:shadow-lg transition-shadow">
              <div className="inline-flex items-center justify-center h-12 w-12 rounded-lg bg-[#00B2A9]/10 mb-4">
                <Users className="h-6 w-6 text-[#00B2A9]" />
              </div>
              <h3 className="text-xl font-bold mb-2">Player Comparisons</h3>
              <p className="text-gray-600 mb-4">
                Compare up to 6 players side-by-side with radar charts, percentile rankings, and trend analysis.
              </p>
              <Link
                href="/compare"
                className="text-[#FE5000] font-semibold hover:text-[#CC4000] inline-flex items-center"
              >
                Start Comparing
                <ArrowRight className="ml-1 h-4 w-4" />
              </Link>
            </div>

            <div className="bg-white rounded-xl shadow-md p-6 hover:shadow-lg transition-shadow">
              <div className="inline-flex items-center justify-center h-12 w-12 rounded-lg bg-[#1D2951]/10 mb-4">
                <Target className="h-6 w-6 text-[#1D2951]" />
              </div>
              <h3 className="text-xl font-bold mb-2">Fantasy & Betting</h3>
              <p className="text-gray-600 mb-4">
                Fantasy rankings, trade analyzer, matchup tools, and betting prop performance tracking.
              </p>
              <Link
                href="/fantasy"
                className="text-[#FE5000] font-semibold hover:text-[#CC4000] inline-flex items-center"
              >
                View Tools
                <ArrowRight className="ml-1 h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Quick Leaders Preview */}
      <section className="py-16 bg-gray-50">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center mb-8">
            <h2 className="text-3xl font-bold">Top Performers</h2>
            <Link
              href="/stats"
              className="text-[#FE5000] font-semibold hover:text-[#CC4000] inline-flex items-center"
            >
              View All Leaders
              <ArrowRight className="ml-1 h-4 w-4" />
            </Link>
          </div>
          <div className="grid md:grid-cols-3 gap-6">
            {['Points', 'Rebounds', 'Assists'].map((stat) => (
              <div key={stat} className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-lg font-bold mb-4 text-gray-900">{stat} Leaders</h3>
                <div className="space-y-3">
                  {[1, 2, 3].map((rank) => (
                    <div key={rank} className="flex items-center space-x-3">
                      <div className="flex-shrink-0 w-8 h-8 rounded-full bg-gradient-to-br from-[#FE5000] to-[#FF7633] flex items-center justify-center text-white font-bold text-sm">
                        {rank}
                      </div>
                      <div className="flex-1 min-w-0">
                        <div className="text-sm font-medium text-gray-900 truncate">
                          Player Name
                        </div>
                        <div className="text-xs text-gray-500">TEAM • POS</div>
                      </div>
                      <div className="font-mono font-bold text-[#FE5000]">
                        {stat === 'Points' ? '22.5' : stat === 'Rebounds' ? '10.2' : '8.7'}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing Preview */}
      <section className="py-16">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <h2 className="text-3xl font-bold text-center mb-4">
            Choose Your Plan
          </h2>
          <p className="text-gray-600 text-center mb-12 max-w-2xl mx-auto">
            Start free, upgrade when you need more. All plans include our unique advanced metrics.
          </p>
          <div className="grid md:grid-cols-3 gap-8 max-w-5xl mx-auto">
            {/* Free */}
            <div className="bg-white rounded-xl shadow-md p-8 border-2 border-gray-200">
              <h3 className="text-2xl font-bold mb-2">Free</h3>
              <div className="mb-6">
                <span className="text-4xl font-bold">$0</span>
                <span className="text-gray-600">/forever</span>
              </div>
              <ul className="space-y-3 mb-8">
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">✓</span>
                  <span className="text-gray-600">Unlimited comparisons</span>
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">✓</span>
                  <span className="text-gray-600">All advanced metrics</span>
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">✓</span>
                  <span className="text-gray-600">Shot charts</span>
                </li>
              </ul>
              <Link
                href="/compare"
                className="block w-full text-center px-6 py-3 bg-gray-100 hover:bg-gray-200 text-gray-900 font-semibold rounded-lg transition-colors"
              >
                Get Started
              </Link>
            </div>

            {/* Premium */}
            <div className="bg-gradient-to-br from-[#FE5000] to-[#FF7633] rounded-xl shadow-lg p-8 text-white transform scale-105 relative">
              <div className="absolute top-4 right-4 bg-white text-[#FE5000] text-xs font-bold px-3 py-1 rounded-full">
                POPULAR
              </div>
              <h3 className="text-2xl font-bold mb-2">Premium</h3>
              <div className="mb-6">
                <span className="text-4xl font-bold">$7.99</span>
                <span className="text-white/90">/month</span>
              </div>
              <ul className="space-y-3 mb-8">
                <li className="flex items-start">
                  <span className="mr-2">✓</span>
                  <span>Everything in Free</span>
                </li>
                <li className="flex items-start">
                  <span className="mr-2">✓</span>
                  <span>Export data (CSV, PDF)</span>
                </li>
                <li className="flex items-start">
                  <span className="mr-2">✓</span>
                  <span>Betting prop analysis</span>
                </li>
                <li className="flex items-start">
                  <span className="mr-2">✓</span>
                  <span>Ad-free experience</span>
                </li>
              </ul>
              <Link
                href="/pricing"
                className="block w-full text-center px-6 py-3 bg-white hover:bg-gray-100 text-[#FE5000] font-semibold rounded-lg transition-colors"
              >
                Upgrade Now
              </Link>
            </div>

            {/* Pro */}
            <div className="bg-white rounded-xl shadow-md p-8 border-2 border-gray-200">
              <h3 className="text-2xl font-bold mb-2">Pro</h3>
              <div className="mb-6">
                <span className="text-4xl font-bold">$14.99</span>
                <span className="text-gray-600">/month</span>
              </div>
              <ul className="space-y-3 mb-8">
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">✓</span>
                  <span className="text-gray-600">Everything in Premium</span>
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">✓</span>
                  <span className="text-gray-600">API access</span>
                </li>
                <li className="flex items-start">
                  <span className="text-green-500 mr-2">✓</span>
                  <span className="text-gray-600">Priority support</span>
                </li>
              </ul>
              <Link
                href="/pricing"
                className="block w-full text-center px-6 py-3 bg-[#1D2951] hover:bg-[#151F3D] text-white font-semibold rounded-lg transition-colors"
              >
                Go Pro
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-16 bg-gradient-to-r from-[#FE5000] to-[#FF7633]">
        <div className="mx-auto max-w-4xl px-4 sm:px-6 lg:px-8 text-center text-white">
          <h2 className="text-3xl md:text-4xl font-bold mb-4">
            Ready to Dive Deeper?
          </h2>
          <p className="text-xl mb-8 text-white/90">
            Start comparing players with the most comprehensive WNBA stats platform.
          </p>
          <Link
            href="/compare"
            className="inline-flex items-center px-8 py-4 bg-white hover:bg-gray-100 text-[#FE5000] font-semibold rounded-lg transition-colors shadow-lg"
          >
            Compare Players Now
            <ArrowRight className="ml-2 h-5 w-5" />
          </Link>
        </div>
      </section>
    </div>
  );
}
