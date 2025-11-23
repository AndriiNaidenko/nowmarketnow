import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Loader2, Copy, Check, Coins, ExternalLink } from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';

const CryptoPaymentPage = () => {
  const { paymentId } = useParams();
  const navigate = useNavigate();
  const [payment, setPayment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [copied, setCopied] = useState(false);
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState('');

  // Fetch payment details
  useEffect(() => {
    const fetchPayment = async () => {
      try {
        const response = await fetch(
          `${process.env.REACT_APP_BACKEND_URL}/api/payment/check-crypto/${paymentId}`
        );
        const data = await response.json();
        
        if (data.payment_id) {
          setPayment(data);
          
          // If already completed, redirect to success
          if (data.status === 'completed') {
            setTimeout(() => navigate('/premium/success'), 1000);
          }
        } else {
          setError('Payment not found');
        }
      } catch (err) {
        setError('Failed to load payment details');
      } finally {
        setLoading(false);
      }
    };

    if (paymentId) {
      fetchPayment();
    }
  }, [paymentId, navigate]);

  // Poll for payment confirmation
  useEffect(() => {
    if (!payment || payment.status !== 'pending') return;

    const interval = setInterval(async () => {
      try {
        setChecking(true);
        const response = await fetch(
          `${process.env.REACT_APP_BACKEND_URL}/api/payment/check-crypto/${paymentId}`
        );
        const data = await response.json();
        
        if (data.status === 'completed') {
          setPayment(data);
          setTimeout(() => navigate('/premium/success'), 2000);
        } else if (data.status === 'expired') {
          setPayment(data);
        }
      } catch (err) {
        console.error('Error checking payment:', err);
      } finally {
        setChecking(false);
      }
    }, 10000); // Check every 10 seconds

    return () => clearInterval(interval);
  }, [payment, paymentId, navigate]);

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-cyan-400" />
      </div>
    );
  }

  if (error || !payment) {
    return (
      <div className="container mx-auto px-4 py-16">
        <Alert variant="destructive">
          <AlertDescription>{error || 'Payment not found'}</AlertDescription>
        </Alert>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-16">
      <Card className="max-w-2xl mx-auto bg-gray-900 border-gray-800">
        <CardHeader>
          <CardTitle className="text-2xl text-center flex items-center justify-center gap-2">
            <Coins className="w-6 h-6 text-cyan-400" />
            {payment.status === 'pending' ? 'Send Payment' : 
             payment.status === 'completed' ? 'Payment Confirmed!' : 
             'Payment Expired'}
          </CardTitle>
        </CardHeader>
        
        <CardContent className="space-y-6">
          {payment.status === 'pending' && (
            <>
              {/* Amount */}
              <div className="text-center">
                <p className="text-gray-400 mb-2">Send exactly:</p>
                <div className="text-4xl font-bold text-cyan-400">
                  {payment.amount} USDT
                </div>
                <p className="text-sm text-gray-500 mt-2">TRC-20 (TRON Network)</p>
              </div>

              {/* QR Code */}
              <div className="flex justify-center">
                <div className="bg-white p-4 rounded-lg">
                  <QRCodeSVG 
                    value={`tron:${payment.wallet_address}?amount=${payment.amount}`}
                    size={200}
                  />
                </div>
              </div>

              {/* Wallet Address */}
              <div>
                <p className="text-sm text-gray-400 mb-2">Wallet Address:</p>
                <div className="flex items-center gap-2 bg-gray-800 p-3 rounded-lg">
                  <code className="flex-1 text-sm break-all text-gray-300">
                    {payment.wallet_address}
                  </code>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => copyToClipboard(payment.wallet_address)}
                  >
                    {copied ? <Check className="w-4 h-4" /> : <Copy className="w-4 h-4" />}
                  </Button>
                </div>
              </div>

              {/* Instructions */}
              <Alert>
                <AlertDescription>
                  <ol className="list-decimal list-inside space-y-2 text-sm">
                    <li>Send <strong>exactly {payment.amount} USDT</strong> (TRC-20)</li>
                    <li>To the wallet address above</li>
                    <li>Wait for blockchain confirmation (1-3 minutes)</li>
                    <li>Your Premium will be activated automatically</li>
                  </ol>
                </AlertDescription>
              </Alert>

              {/* Status */}
              <div className="text-center">
                {checking ? (
                  <div className="flex items-center justify-center gap-2 text-cyan-400">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    <span>Checking for payment...</span>
                  </div>
                ) : (
                  <p className="text-gray-400">
                    ⏳ Waiting for payment...
                  </p>
                )}
              </div>

              {/* View on TronScan */}
              <div className="text-center">
                <a
                  href={`https://tronscan.org/#/address/${payment.wallet_address}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-sm text-cyan-400 hover:text-cyan-300 inline-flex items-center gap-1"
                >
                  View on TronScan <ExternalLink className="w-3 h-3" />
                </a>
              </div>

              {/* Exchanges and Support */}
              <div className="border-t border-gray-800 pt-6 mt-6 space-y-4">
                <div className="text-center">
                  <p className="text-sm text-gray-400 mb-3">💱 Recommended Exchanges:</p>
                  <div className="flex justify-center gap-4">
                    <a
                      href="https://www.binance.com/referral/earn-together/refer2earn-usdc/claim?hl=uk-UA&ref=GRO_28502_BN3HL&utm_source=default&utm_medium=app_share_link_telegram"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-sm text-yellow-400 hover:text-yellow-300 font-medium"
                    >
                      Binance
                    </a>
                    <span className="text-gray-600">•</span>
                    <a
                      href="https://www.bybit.com/invite?ref=RQDG9E"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-sm text-yellow-400 hover:text-yellow-300 font-medium"
                    >
                      Bybit
                    </a>
                  </div>
                </div>

                <div className="text-center">
                  <p className="text-sm text-gray-500">
                    ❓ Payment issues?{' '}
                    <a
                      href="https://t.me/marketnow_ai?direct"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-cyan-400 hover:text-cyan-300"
                    >
                      Contact us on Telegram
                    </a>
                  </p>
                </div>
              </div>
            </>
          )}

          {payment.status === 'completed' && (
            <div className="text-center space-y-4">
              <div className="text-6xl">✅</div>
              <p className="text-xl text-green-400 font-semibold">
                Payment Confirmed!
              </p>
              <p className="text-gray-400">
                Your Premium subscription has been activated
              </p>
              <p className="text-sm text-gray-500">
                Transaction: <code className="text-xs">{payment.tx_hash}</code>
              </p>
            </div>
          )}

          {payment.status === 'expired' && (
            <div className="text-center space-y-4">
              <div className="text-6xl">⏰</div>
              <p className="text-xl text-orange-400 font-semibold">
                Payment Expired
              </p>
              <p className="text-gray-400">
                This payment request has expired. Please create a new one.
              </p>
              <Button onClick={() => navigate('/premium')}>
                Back to Premium
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default CryptoPaymentPage;
