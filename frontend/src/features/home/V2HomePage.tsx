import {
  ArrowUpRight,
  BriefcaseBusiness,
  FileSearch,
  Layers3,
  MessageSquareMore,
  Search,
} from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { trackEvent } from "../../app/analytics";
import { findJobByTitle, popularJobs, searchJobs } from "../../data/jobLibrary";
import "./v2-home.css";

const entries = [
  {
    to: "/app/jd",
    title: "JD判断",
    description: "对照目标岗位，找出简历还没讲清楚的经历。",
    action: "开始整理简历",
    icon: FileSearch,
    tone: "sand",
  },
  {
    to: "/app/interview",
    title: "模拟面试",
    description: "围绕真实公司和岗位连续追问，练到能完整回答。",
    action: "选择公司面试",
    icon: MessageSquareMore,
    tone: "blue",
  },
  {
    to: "/app/deep-dive",
    title: "项目深挖",
    description: "回看面试中的项目追问，保留对话和阶段总结。",
    action: "查看深挖记录",
    icon: Layers3,
    tone: "mint",
  },
] as const;

export function V2HomePage() {
  const [query, setQuery] = useState("");
  const [activeTitle, setActiveTitle] = useState<string>(popularJobs[0]);
  const activeJob = findJobByTitle(activeTitle);
  const results = searchJobs(query).slice(0, 6);

  return (
    <div className="v2-home">
      <section className="v2-home__stage">
        <div className="v2-home__intro">
          <div>
            <p className="v2-home__welcome">请开始模拟面试吧！</p>
            <h1>从一份真实经历，练到面试现场。</h1>
          </div>
          <p className="v2-home__intro-note">
            先判断简历是否讲清岗位要求，再进入有上下文的模拟面试。
          </p>
        </div>

        <div className="v2-entry-grid">
          {entries.map((entry, index) => {
            const Icon = entry.icon;
            return (
              <Link
                className={`v2-entry-card v2-entry-card--${entry.tone}`}
                to={entry.to}
                key={entry.to}
                onClick={() =>
                  trackEvent("v2_home_feature_clicked", { feature: entry.title })
                }
              >
                <div className="v2-entry-card__top">
                  <span className="v2-entry-card__index">0{index + 1}</span>
                  <span className="v2-entry-card__icon"><Icon size={23} /></span>
                </div>
                <div>
                  <h2>{entry.title}</h2>
                  <p>{entry.description}</p>
                </div>
                <span className="v2-entry-card__action">
                  {entry.action}
                  <ArrowUpRight size={18} />
                </span>
              </Link>
            );
          })}
        </div>
      </section>

      <section className="v2-home__jobs" aria-labelledby="popular-jobs-heading">
        <div className="v2-home__jobs-head">
          <div>
            <p>岗位参考</p>
            <h2 id="popular-jobs-heading">热门岗位</h2>
          </div>
          <label className="v2-home__search">
            <Search size={18} />
            <span className="sr-only">搜索岗位</span>
            <input
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="搜索岗位、技能或行业"
            />
          </label>
        </div>

        <div className="v2-home__job-tabs" role="tablist" aria-label="热门岗位">
          {popularJobs.map((title) => (
            <button
              key={title}
              type="button"
              role="tab"
              aria-selected={activeTitle === title}
              className={activeTitle === title ? "is-active" : ""}
              onClick={() => setActiveTitle(title)}
            >
              {title}
            </button>
          ))}
        </div>

        {query ? (
          <div className="v2-home__search-results" aria-live="polite">
            {results.length > 0 ? (
              results.map((job) => (
                <button
                  type="button"
                  key={`${job.industry}-${job.title}`}
                  onClick={() => {
                    setActiveTitle(job.title);
                    setQuery("");
                  }}
                >
                  <span>{job.industry}</span>
                  <strong>{job.title}</strong>
                  <ArrowUpRight size={16} />
                </button>
              ))
            ) : (
              <p>没有找到对应岗位，可在“更多岗位查询”中更换关键词。</p>
            )}
          </div>
        ) : null}

        {activeJob ? (
          <article className="v2-home__job-detail">
            <div className="v2-home__job-symbol">
              <BriefcaseBusiness size={24} />
            </div>
            <div>
              <span>{activeJob.industry}</span>
              <h3>{activeJob.title}</h3>
              <p>{activeJob.summary}</p>
            </div>
            <div className="v2-home__skills">
              {activeJob.skills.map((skill) => <span key={skill}>{skill}</span>)}
            </div>
            <Link to="/app/jobs">
              查看岗位分类
              <ArrowUpRight size={17} />
            </Link>
          </article>
        ) : null}
      </section>
    </div>
  );
}
