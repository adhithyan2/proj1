import React, { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import AppShell from '../components/AppShell';
import {
  Button, Chip, DataSourceBadge, EmptyState, ErrorState, GlassCard,
  LoadingSkeleton, Notice, SimulatedDataBadge, StatusChip, TextInput, Field,
} from '../components/primitives';
import { useLasakData } from '../hooks/useLasakData';
import {
  downloadCertificate, getCertificates, issueCertificate, verifyCertificate,
} from '../services/lasakApi';

// Increment 5: certificates (eligibility checklist, issue, my certificates,
// download, verify link) + public verification page. Issuing/downloading are
// real-API only; verification never shows a fake "valid" (only the explicit
// demo code, clearly labelled).

const formatDate = (value) => {
  if (!value) return null;
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? String(value)
    : date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
};

function CertificateCard({ certificate, demo }) {
  const [downloading, setDownloading] = useState(false);
  const [notice, setNotice] = useState(null);
  const [copied, setCopied] = useState(false);
  const verifyPath = `/verify/${encodeURIComponent(certificate.code)}`;

  const handleDownload = async () => {
    if (downloading) return;
    setNotice(null);
    if (demo) {
      setNotice('Demo preview — sign in with live data to download a real certificate.');
      return;
    }
    setDownloading(true);
    try {
      const { blob, filename } = await downloadCertificate(certificate.code);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename || `lasak-certificate-${certificate.code}.pdf`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (error) {
      setNotice(`Download failed: ${error?.message || 'something went wrong.'}`);
    } finally {
      setDownloading(false);
    }
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(`${window.location.origin}${verifyPath}`);
      setCopied(true);
    } catch {
      setNotice('Could not copy automatically — copy the verification link below.');
    }
  };

  return (
    <GlassCard aria-label={`Certificate ${certificate.code}`} className="tw-grid tw-gap-3">
      <p className="tw-flex tw-flex-wrap tw-items-center tw-gap-2">
        <i className="bi bi-award tw-text-2xl tw-text-gold" aria-hidden="true" />
        <span className="tw-font-display tw-text-lg tw-font-bold tw-flex-1">
          {certificate.courseTitle || 'LASAK EDU Certificate'}
        </span>
        <StatusChip status={certificate.status} />
      </p>
      <dl className="tw-grid tw-gap-1.5 tw-text-sm">
        <div className="tw-flex tw-flex-wrap tw-gap-2">
          <dt className="tw-font-semibold tw-min-w-[130px]">Certificate code</dt>
          <dd className="tw-font-mono">{certificate.code || '—'}</dd>
        </div>
        {certificate.studentName && (
          <div className="tw-flex tw-flex-wrap tw-gap-2">
            <dt className="tw-font-semibold tw-min-w-[130px]">Issued to</dt>
            <dd className="tw-text-muted">{certificate.studentName}</dd>
          </div>
        )}
        {certificate.issuedAt && (
          <div className="tw-flex tw-flex-wrap tw-gap-2">
            <dt className="tw-font-semibold tw-min-w-[130px]">Issued</dt>
            <dd className="tw-text-muted">{formatDate(certificate.issuedAt)}</dd>
          </div>
        )}
        <div className="tw-flex tw-flex-wrap tw-gap-2">
          <dt className="tw-font-semibold tw-min-w-[130px]">Verify at</dt>
          <dd>
            <Link to={verifyPath} className="tw-text-primary tw-font-semibold tw-break-all">
              {window.location.origin}{verifyPath}
            </Link>
          </dd>
        </div>
      </dl>
      <div className="tw-flex tw-flex-wrap tw-gap-2">
        <Button onClick={handleDownload} disabled={downloading || !certificate.code}>
          <i className={`bi ${downloading ? 'bi-arrow-repeat tw-animate-spin' : 'bi-download'}`} aria-hidden="true" />
          {downloading ? 'Downloading…' : 'Download certificate'}
        </Button>
        <Button variant="ghost" onClick={handleCopy}>
          <i className={`bi ${copied ? 'bi-check2' : 'bi-link-45deg'}`} aria-hidden="true" />
          {copied ? 'Link copied' : 'Copy verify link'}
        </Button>
        <Button variant="ghost" to={verifyPath}>
          <i className="bi bi-patch-check" aria-hidden="true" /> Verify
        </Button>
      </div>
      {notice && <p role="alert" className="tw-text-sm tw-text-error">{notice}</p>}
    </GlassCard>
  );
}

export function CertificatesPage() {
  const navigate = useNavigate();
  const { status, data, error, retry } = useLasakData(getCertificates);
  const [issued, setIssued] = useState([]);
  const [issuing, setIssuing] = useState(false);
  const [notice, setNotice] = useState(null);
  const [verifyCode, setVerifyCode] = useState('');

  if (status === 'loading') return <AppShell><LoadingSkeleton rows={4} label="Loading certificates" /></AppShell>;
  if (status === 'error') return <AppShell><ErrorState message={error?.message} onRetry={retry} /></AppShell>;

  const demo = data.simulated;
  const { eligibility } = data;
  const certificates = [...issued, ...data.certificates
    .filter((c) => !issued.some((i) => i.code && i.code === c.code))];

  const handleIssue = async () => {
    if (issuing) return;
    if (demo) {
      setNotice({
        tone: 'error',
        message: 'Demo preview: no certificate was issued. Sign in with live data once you are eligible.',
      });
      return;
    }
    setIssuing(true);
    setNotice(null);
    try {
      const result = await issueCertificate();
      setIssued((current) => [result.certificate, ...current]);
      setNotice({
        tone: 'success',
        message: `Certificate issued${result.certificate.code ? ` — code ${result.certificate.code}` : ''}. Download it below or share the verification link.`,
      });
    } catch (issueError) {
      setNotice({ tone: 'error', message: `Could not issue the certificate: ${issueError?.message || 'something went wrong.'}` });
    } finally {
      setIssuing(false);
    }
  };

  return (
    <AppShell>
      <div className="tw-flex tw-flex-wrap tw-items-start tw-gap-3 tw-mb-6">
        <div className="tw-flex-1 tw-min-w-[220px]">
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold">Certificates</h1>
          <p className="tw-text-muted tw-mt-1">
            Finish the course requirements, issue your certificate, and share a public verification link.
          </p>
        </div>
        <DataSourceBadge simulated={demo} fallbackReason={data.fallbackReason} />
      </div>
      {demo && (
        <div className="tw-mb-4">
          <Notice tone="info">Simulated demo preview — sign in with live data to see your real eligibility and certificates.</Notice>
        </div>
      )}
      {notice && <div className="tw-mb-4"><Notice tone={notice.tone}>{notice.message}</Notice></div>}

      <div className="tw-grid tw-gap-4 lg:tw-grid-cols-2 tw-items-start">
        <GlassCard aria-label="Certificate eligibility">
          <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-3">Eligibility</h2>
          {eligibility.checks.length > 0 ? (
            <ul className="tw-grid tw-gap-2">
              {eligibility.checks.map((check) => (
                <li key={check.key}
                  className="tw-flex tw-items-start tw-gap-2.5 tw-rounded-lasak tw-border tw-border-solid tw-border-outlineVariant tw-bg-containerLow tw-px-3 tw-py-2.5">
                  <i className={`bi ${check.passed ? 'bi-check-circle-fill tw-text-success' : 'bi-circle tw-text-muted'} tw-mt-0.5`} aria-hidden="true" />
                  <span>
                    <span className="tw-block tw-text-sm tw-font-semibold">{check.label}</span>
                    {check.detail && <span className="tw-block tw-text-xs tw-text-muted">{check.detail}</span>}
                    <span className="tw-sr-only">{check.passed ? 'met' : 'not met yet'}</span>
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="tw-text-sm tw-text-muted">No eligibility checks were returned.</p>
          )}
          {eligibility.reasons.length > 0 && (
            <ul className="tw-grid tw-gap-1 tw-mt-3">
              {eligibility.reasons.map((reason, i) => (
                <li key={i} className="tw-text-sm tw-text-muted">
                  <i className="bi bi-info-circle tw-mr-1.5" aria-hidden="true" />{reason}
                </li>
              ))}
            </ul>
          )}
          <div className="tw-mt-4 tw-flex tw-flex-wrap tw-items-center tw-gap-3">
            <Button onClick={handleIssue} disabled={issuing || (!eligibility.eligible && !demo)}>
              <i className={`bi ${issuing ? 'bi-arrow-repeat tw-animate-spin' : 'bi-award'}`} aria-hidden="true" />
              {issuing ? 'Issuing…' : 'Issue my certificate'}
            </Button>
            {eligibility.eligible
              ? <Chip icon="bi-check-circle" tone="tw-text-success tw-border-outlineVariant">Eligible</Chip>
              : <span className="tw-text-sm tw-text-muted">Complete the checks above to unlock issuing.</span>}
          </div>
        </GlassCard>

        <div className="tw-grid tw-gap-4">
          <GlassCard aria-label="Verify a certificate">
            <h2 className="tw-font-display tw-text-xl tw-font-bold tw-mb-2">Verify a certificate</h2>
            <p className="tw-text-sm tw-text-muted tw-mb-3">
              Anyone can check a LASAK EDU certificate code — no sign-in needed.
            </p>
            <form className="tw-flex tw-flex-wrap tw-items-end tw-gap-2"
              onSubmit={(e) => {
                e.preventDefault();
                if (verifyCode.trim()) navigate(`/verify/${encodeURIComponent(verifyCode.trim())}`);
              }}>
              <div className="tw-flex-1 tw-min-w-[180px]">
                <Field label="Certificate code" htmlFor="verify-code-input">
                  <TextInput id="verify-code-input" value={verifyCode}
                    onChange={(e) => setVerifyCode(e.target.value)} placeholder="e.g. LASAK-2026-XXXX" />
                </Field>
              </div>
              <Button type="submit" variant="ghost" disabled={!verifyCode.trim()}>
                <i className="bi bi-patch-check" aria-hidden="true" /> Verify
              </Button>
            </form>
          </GlassCard>

          <div aria-label="My certificates" className="tw-grid tw-gap-4">
            <h2 className="tw-font-display tw-text-xl tw-font-bold">
              My certificates{certificates.length ? ` (${certificates.length})` : ''}
            </h2>
            {certificates.length === 0 ? (
              <GlassCard>
                <EmptyState icon="bi-award" title="No certificates yet"
                  message="Once you meet every eligibility check, issue your certificate here." />
              </GlassCard>
            ) : certificates.map((certificate) => (
              <CertificateCard key={certificate.id || certificate.code} certificate={certificate} demo={demo} />
            ))}
          </div>
        </div>
      </div>
    </AppShell>
  );
}

// Public verification — routed outside ProtectedRoute, no sign-in required.
export function VerifyCertificatePage() {
  const { code } = useParams();
  const { status, data, error, retry } = useLasakData(
    () => verifyCertificate(code), [code],
  );

  return (
    <div className="lasak-root">
      <main className="tw-max-w-shell tw-mx-auto tw-px-4 sm:tw-px-6 tw-py-10">
      <div className="tw-max-w-2xl tw-mx-auto tw-grid tw-gap-4">
        <div className="tw-text-center">
          <p className="tw-font-display tw-font-bold tw-text-lg">
            <span className="tw-text-primary">LASAK</span> EDU
          </p>
          <h1 className="tw-font-display tw-text-3xl sm:tw-text-4xl tw-font-bold tw-mt-2">
            Certificate verification
          </h1>
          <p className="tw-text-muted tw-mt-1">
            Code <span className="tw-font-mono">{code}</span>
          </p>
        </div>

        {status === 'loading' && <LoadingSkeleton rows={2} label="Verifying certificate" />}

        {status === 'error' && (
          <GlassCard className="tw-text-center tw-py-10" role="alert">
            <i className="bi bi-x-octagon tw-text-4xl tw-text-error" aria-hidden="true" />
            <h2 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-2">
              {error?.status === 404 ? 'Certificate not found' : 'Could not verify'}
            </h2>
            <p className="tw-text-sm tw-text-muted tw-mt-2 tw-mb-5">
              {error?.status === 404
                ? 'No certificate exists with this code. Check the code for typos — verification never guesses.'
                : `${error?.message || 'The verification service did not respond.'} This does not mean the certificate is invalid; try again.`}
            </p>
            <Button onClick={retry}><i className="bi bi-arrow-clockwise" aria-hidden="true" /> Try again</Button>
          </GlassCard>
        )}

        {status === 'ready' && data && (
          <GlassCard className="tw-text-center tw-py-10" aria-label="Verification result">
            {data.simulated && (
              <p className="tw-flex tw-justify-center tw-mb-3"><SimulatedDataBadge /></p>
            )}
            <i className={`bi ${data.valid ? 'bi-patch-check-fill tw-text-success' : 'bi-x-octagon tw-text-error'} tw-text-5xl`} aria-hidden="true" />
            <h2 className="tw-font-display tw-text-2xl tw-font-bold tw-mt-3">
              {data.simulated
                ? 'Demo certificate (simulated)'
                : data.valid ? 'Valid certificate' : 'Not a valid certificate'}
            </h2>
            {data.simulated && (
              <p className="tw-text-sm tw-text-muted tw-mt-2">
                This is the labelled demo code — it is not a real issued certificate.
              </p>
            )}
            {!data.valid && !data.simulated && (
              <p className="tw-text-sm tw-text-muted tw-mt-2">
                This code exists but is not currently valid{data.status ? ` (status: ${String(data.status).replace(/_/g, ' ')})` : ''}.
              </p>
            )}
            {(data.studentName || data.courseTitle || data.issuedAt) && (
              <dl className="tw-grid tw-gap-2 tw-text-left tw-max-w-md tw-mx-auto tw-mt-6 tw-text-sm">
                {data.studentName && (
                  <div className="tw-flex tw-flex-wrap tw-gap-2">
                    <dt className="tw-font-semibold tw-min-w-[130px]">Issued to</dt>
                    <dd>{data.studentName}</dd>
                  </div>
                )}
                {data.courseTitle && (
                  <div className="tw-flex tw-flex-wrap tw-gap-2">
                    <dt className="tw-font-semibold tw-min-w-[130px]">Course</dt>
                    <dd>{data.courseTitle}</dd>
                  </div>
                )}
                {data.issuedAt && (
                  <div className="tw-flex tw-flex-wrap tw-gap-2">
                    <dt className="tw-font-semibold tw-min-w-[130px]">Issued</dt>
                    <dd>{formatDate(data.issuedAt)}</dd>
                  </div>
                )}
                <div className="tw-flex tw-flex-wrap tw-gap-2">
                  <dt className="tw-font-semibold tw-min-w-[130px]">Status</dt>
                  <dd><StatusChip status={data.status} /></dd>
                </div>
              </dl>
            )}
          </GlassCard>
        )}

        <p className="tw-text-center tw-text-sm tw-text-muted">
          Verification is public and does not require a LASAK EDU account.
        </p>
      </div>
      </main>
    </div>
  );
}
