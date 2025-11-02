'use client';

import { useState } from 'react';
import Link from 'next/link';
import { Check, Loader2 } from 'lucide-react';
import { createCheckoutSession } from '@/lib/stripe';

// Stripe Price IDs (these would be created in Stripe Dashboard)
const PRICE_IDS = {
  premium_monthly: process.env.NEXT_PUBLIC_STRIPE_PRICE_PREMIUM_MONTHLY || 'price_premium_monthly',
  premium_yearly: process.env.NEXT_PUBLIC_STRIPE_PRICE_PREMIUM_YEARLY || 'price_premium_yearly',
  pro_monthly: process.env.NEXT_PUBLIC_STRIPE_PRICE_PRO_MONTHLY || 'price_pro_monthly',
  pro_yearly: process.env.NEXT_PUBLIC_STRIPE_PRICE_PRO_YEARLY || 'price_pro_yearly',
};

const plans = [
  {
    name: 'Free',
    price: 0,
    period: 'forever',
    description: 'Perfect for casual fans',
    features: [
      'Unlimited player comparisons',
      'All advanced metrics',
      'Interactive shot charts',
      'Game logs and trends',
      'Player profiles',
      'Stat leaders',
    ],
    cta: 'Get Started',
    ctaHref: '/compare',
    featured: false,
  },
  {
    name: 'Premium',
    price: 7.99,
    period: 'month',
    yearlyPrice: 49,
    description: 'For serious fans and fantasy players',
    features: [
      'Everything in Free',
      'Export data (CSV, PDF)',
      'Betting prop analysis',
      'Historical performance tracking',
      'Fantasy trade analyzer',
      'Ad-free experience',
      'Priority support',
    ],
    cta: 'Upgrade to Premium',
    ctaHref: '/signup?plan=premium',
    featured: true,
  },
  {
    name: 'Pro',
    price: 14.99,
    period: 'month',
    yearlyPrice: 99,
    description: 'For professionals and data analysts',
    features: [
      'Everything in Premium',
      'API access with documentation',
      'Webhook notifications',
      'Custom stat alerts',
      'Bulk data export',
      'Advanced filtering',
      'White-label reports',
      'Dedicated support',
    ],
    cta: 'Go Pro',
    ctaHref: '/signup?plan=pro',
    featured: false,
  },
];

const faqs = [
  {
    question: 'Can I cancel my subscription anytime?',
    answer: 'Yes, you can cancel your subscription at any time. Your access will continue until the end of your billing period.',
  },
  {
    question: 'What payment methods do you accept?',
    answer: 'We accept all major credit cards (Visa, Mastercard, American Express) through Stripe, our secure payment processor.',
  },
  {
    question: 'Do you offer refunds?',
    answer: 'We offer a 7-day money-back guarantee for all paid plans. If you\'re not satisfied, contact us for a full refund.',
  },
  {
    question: 'What is API access?',
    answer: 'Pro plan includes full REST API access to all our data endpoints with comprehensive documentation. Perfect for building your own applications.',
  },
  {
    question: 'Can I upgrade or downgrade my plan?',
    answer: 'Yes, you can change your plan at any time. Upgrades take effect immediately, and downgrades will apply at the end of your current billing period.',
  },
  {
    question: 'Is there a discount for annual billing?',
    answer: 'Yes! Save over 30% by choosing annual billing on Premium or Pro plans.',
  },
];

export default function PricingPage() {
  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="text-center mb-12">
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 mb-4">
            Simple, Transparent Pricing
          </h1>
          <p className="text-xl text-gray-600 max-w-2xl mx-auto">
            Start free and upgrade when you need more. All plans include our unique advanced metrics.
          </p>
        </div>

        {/* Pricing Cards */}
        <div className="grid md:grid-cols-3 gap-8 max-w-6xl mx-auto mb-16">
          {plans.map((plan) => (
            <div
              key={plan.name}
              className={`bg-white rounded-2xl shadow-lg overflow-hidden ${
                plan.featured ? 'ring-4 ring-[#FE5000] transform scale-105' : ''
              }`}
            >
              {plan.featured && (
                <div className="bg-gradient-to-r from-[#FE5000] to-[#FF7633] text-white text-center py-2 text-sm font-semibold">
                  MOST POPULAR
                </div>
              )}
              <div className="p-8">
                <h3 className="text-2xl font-bold text-gray-900 mb-2">
                  {plan.name}
                </h3>
                <p className="text-gray-600 mb-6">{plan.description}</p>
                
                <div className="mb-6">
                  <div className="flex items-baseline">
                    <span className="text-5xl font-bold text-gray-900">
                      ${plan.price}
                    </span>
                    <span className="text-gray-600 ml-2">/{plan.period}</span>
                  </div>
                  {plan.yearlyPrice && (
                    <div className="mt-2 text-sm text-gray-600">
                      or ${plan.yearlyPrice}/year (save ${((plan.price * 12) - plan.yearlyPrice).toFixed(2)})
                    </div>
                  )}
                </div>

                <Link
                  href={plan.ctaHref}
                  className={`block w-full text-center px-6 py-3 rounded-lg font-semibold transition-colors mb-6 ${
                    plan.featured
                      ? 'bg-[#FE5000] hover:bg-[#CC4000] text-white'
                      : 'bg-gray-900 hover:bg-gray-800 text-white'
                  }`}
                >
                  {plan.cta}
                </Link>

                <ul className="space-y-3">
                  {plan.features.map((feature, index) => (
                    <li key={index} className="flex items-start">
                      <Check className="h-5 w-5 text-[#FE5000] mr-3 flex-shrink-0 mt-0.5" />
                      <span className="text-gray-700">{feature}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          ))}
        </div>

        {/* Feature Comparison Table */}
        <div className="bg-white rounded-2xl shadow-lg p-8 mb-16 overflow-x-auto">
          <h2 className="text-2xl font-bold text-gray-900 mb-6 text-center">
            Feature Comparison
          </h2>
          <table className="min-w-full">
            <thead>
              <tr className="border-b-2 border-gray-200">
                <th className="text-left py-4 px-6 text-gray-700 font-semibold">Feature</th>
                {plans.map((plan) => (
                  <th key={plan.name} className="text-center py-4 px-6 text-gray-700 font-semibold">
                    {plan.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-200">
              <tr>
                <td className="py-4 px-6 text-gray-900">Player Comparisons</td>
                <td className="text-center py-4 px-6">Unlimited</td>
                <td className="text-center py-4 px-6">Unlimited</td>
                <td className="text-center py-4 px-6">Unlimited</td>
              </tr>
              <tr>
                <td className="py-4 px-6 text-gray-900">Advanced Metrics</td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
              </tr>
              <tr>
                <td className="py-4 px-6 text-gray-900">Export Data</td>
                <td className="text-center py-4 px-6 text-gray-400">-</td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
              </tr>
              <tr>
                <td className="py-4 px-6 text-gray-900">Betting Analysis</td>
                <td className="text-center py-4 px-6 text-gray-400">-</td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
              </tr>
              <tr>
                <td className="py-4 px-6 text-gray-900">API Access</td>
                <td className="text-center py-4 px-6 text-gray-400">-</td>
                <td className="text-center py-4 px-6 text-gray-400">-</td>
                <td className="text-center py-4 px-6"><Check className="inline h-5 w-5 text-[#FE5000]" /></td>
              </tr>
            </tbody>
          </table>
        </div>

        {/* FAQ Section */}
        <div className="max-w-3xl mx-auto">
          <h2 className="text-3xl font-bold text-gray-900 mb-8 text-center">
            Frequently Asked Questions
          </h2>
          <div className="space-y-6">
            {faqs.map((faq, index) => (
              <div key={index} className="bg-white rounded-lg shadow-md p-6">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {faq.question}
                </h3>
                <p className="text-gray-600">
                  {faq.answer}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* CTA Section */}
        <div className="mt-16 bg-gradient-to-r from-[#FE5000] to-[#FF7633] rounded-2xl p-12 text-center text-white">
          <h2 className="text-3xl font-bold mb-4">
            Ready to Get Started?
          </h2>
          <p className="text-xl mb-8 text-white/90">
            Join thousands of WNBA fans using StatW for advanced analytics
          </p>
          <Link
            href="/signup"
            className="inline-block px-8 py-4 bg-white hover:bg-gray-100 text-[#FE5000] font-semibold rounded-lg transition-colors shadow-lg"
          >
            Start Free Today
          </Link>
        </div>
      </div>
    </div>
  );
}
