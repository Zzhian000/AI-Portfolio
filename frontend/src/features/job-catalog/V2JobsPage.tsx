import {
  ArrowRight,
  BriefcaseBusiness,
  Building2,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { useDeferredValue, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  allJobs,
  JOB_CATALOG_NOTICE,
  jobLibrary,
  searchJobs,
  type JobCatalogEntry,
} from "../../data/jobLibrary";
import "./jobs.css";

const ALL = "全部行业";

export function V2JobsPage() {
  const [params, setParams] = useSearchParams();
  const requestedId = params.get("job") ?? "";
  const requestedJob = useMemo(
    () => (requestedId ? allJobs.find((job) => job.id === requestedId) : undefined),
    [requestedId],
  );
  const [industry, setIndustry] = useState(
    requestedJob?.industry ?? jobLibrary[0]?.industry ?? ALL,
  );
  const [query, setQuery] = useState(requestedJob?.title ?? "");
  const [selectedId, setSelectedId] = useState(requestedJob?.id ?? "");
  const deferredQuery = useDeferredValue(query);

  const industryEntries = useMemo(
    () => [ALL, ...jobLibrary.map((entry) => entry.industry)],
    [],
  );

  const jobs = useMemo(() => {
    const matches = searchJobs(deferredQuery, 200);
    if (deferredQuery.trim()) return matches;
    return industry === ALL ? matches : matches.filter((job) => job.industry === industry);
  }, [deferredQuery, industry]);

  const selectedJob = jobs.find((job) => job.id === selectedId) ?? jobs[0] ?? null;

  useEffect(() => {
    if (!requestedJob) return;
    setIndustry(requestedJob.industry);
    setQuery(requestedJob.title);
    setSelectedId(requestedJob.id);
  }, [requestedJob]);

  useEffect(() => {
    if (selectedJob && selectedJob.id !== selectedId) setSelectedId(selectedJob.id);
  }, [selectedId, selectedJob]);

  function chooseJob(job: JobCatalogEntry) {
    setSelectedId(job.id);
    setParams({ job: job.id }, { replace: true });
  }

  return (
    <div className="v2-jobs">
      <header className="v2-jobs__hero">
        <div>
          <span>岗位方向参考</span>
          <h1>更多岗位查询</h1>
          <p>
            先把岗位方向和基础能力看懂，再决定往哪里准备。这里的信息不替代招聘方发布的实时 JD。
          </p>
        </div>
        <label className="v2-jobs__search">
          <Search size={20} aria-hidden="true" />
          <span className="sr-only">搜索岗位</span>
          <input
            value={query}
            onChange={(event) => {
              const next = event.target.value;
              setQuery(next);
              if (next.trim()) setIndustry(ALL);
            }}
            placeholder="搜索岗位、技能或行业"
          />
          {query ? (
            <button type="button" onClick={() => setQuery("")}>
              清空
            </button>
          ) : null}
        </label>
      </header>

      <div className="v2-jobs__layout">
        <aside className="v2-jobs__industries" aria-label="行业分类">
          <div className="v2-jobs__aside-title">
            <SlidersHorizontal size={18} />
            <strong>行业分类</strong>
          </div>
          <div className="v2-jobs__industry-list">
            {industryEntries.map((entry) => (
              <button
                type="button"
                key={entry}
                className={industry === entry ? "is-active" : ""}
                onClick={() => {
                  setIndustry(entry);
                  setSelectedId("");
                }}
              >
                <span>{entry}</span>
                {entry === ALL ? (
                  <small>{jobLibrary.reduce((count, item) => count + item.jobs.length, 0)}</small>
                ) : (
                  <small>{jobLibrary.find((item) => item.industry === entry)?.jobs.length}</small>
                )}
              </button>
            ))}
          </div>
        </aside>

        <main className="v2-jobs__results">
          <div className="v2-jobs__result-head">
            <div>
              <span>{industry}</span>
              <h2>{query ? `“${query}”相关岗位` : "常见岗位方向"}</h2>
            </div>
            <strong>{jobs.length} 个方向</strong>
          </div>

          {jobs.length > 0 ? (
            <div className="v2-jobs__grid">
              {jobs.map((job) => (
                <button
                  type="button"
                  className={selectedJob?.id === job.id ? "v2-job-card is-active" : "v2-job-card"}
                  key={job.id}
                  onClick={() => chooseJob(job)}
                >
                  <span className="v2-job-card__industry">
                    <Building2 size={14} />
                    {job.industry}
                  </span>
                  <strong>{job.title}</strong>
                  <p>{job.summary}</p>
                  <span className="v2-job-card__skills">
                    {job.skills.slice(0, 3).map((skill) => (
                      <small key={skill}>{skill}</small>
                    ))}
                  </span>
                  <span className="v2-job-card__more">
                    查看说明
                    <ArrowRight size={15} />
                  </span>
                </button>
              ))}
            </div>
          ) : (
            <div className="v2-jobs__empty">
              <BriefcaseBusiness size={28} />
              <h3>没有找到对应岗位</h3>
              <p>换一个更短的岗位名或技能词再试。</p>
              <button
                type="button"
                onClick={() => {
                  setQuery("");
                  setIndustry(ALL);
                }}
              >
                查看全部方向
              </button>
            </div>
          )}

          {selectedJob ? (
            <section className="v2-job-detail-panel" aria-live="polite">
              <div className="v2-job-detail-panel__head">
                <span className="v2-job-detail-panel__icon">
                  <BriefcaseBusiness size={24} />
                </span>
                <div>
                  <span>{selectedJob.industry}</span>
                  <h3>{selectedJob.title}</h3>
                </div>
              </div>
              <p>{selectedJob.summary}</p>
              <div>
                <strong>常见能力线索</strong>
                <ul>
                  {selectedJob.skills.map((skill) => (
                    <li key={skill}>{skill}</li>
                  ))}
                </ul>
              </div>
              <div className="v2-job-detail-panel__actions">
                <Link to="/app/jd">
                  用目标 JD 判断简历
                  <ArrowRight size={16} />
                </Link>
                <Link to={`/app/interview?job=${encodeURIComponent(selectedJob.id)}`}>
                  查看模拟面试
                </Link>
              </div>
            </section>
          ) : null}

          <p className="v2-jobs__notice">{JOB_CATALOG_NOTICE}</p>
        </main>
      </div>
    </div>
  );
}
