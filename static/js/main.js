document.addEventListener("DOMContentLoaded", () => {
  const themeToggle = document.getElementById("themeToggle");
  const root = document.documentElement;
  const appShell = document.getElementById("appShell");
  const sidebarToggle = document.getElementById("sidebarToggle");
  const sidebarClose = document.getElementById("sidebarClose");
  const sidebarMobileToggle = document.getElementById("sidebarMobileToggle");
  const sidebarOverlay = document.getElementById("sidebarOverlay");

  const applySidebarState = (collapsed) => {
    if (!appShell) return;
    appShell.classList.toggle("sidebar-collapsed", collapsed);
    localStorage.setItem("studyflow-sidebar-collapsed", collapsed ? "1" : "0");
  };

  if (appShell) {
    const collapsedSaved = localStorage.getItem("studyflow-sidebar-collapsed") === "1";
    if (window.matchMedia("(min-width: 851px)").matches) {
      applySidebarState(collapsedSaved);
    }
  }

  if (sidebarToggle) {
    sidebarToggle.addEventListener("click", () => {
      if (!appShell) return;
      const nextCollapsed = !appShell.classList.contains("sidebar-collapsed");
      applySidebarState(nextCollapsed);
    });
  }

  if (sidebarClose) {
    sidebarClose.addEventListener("click", () => {
      if (!appShell) return;
      if (window.matchMedia("(min-width: 851px)").matches) {
        applySidebarState(true);
      } else {
        appShell.classList.remove("sidebar-open-mobile");
      }
    });
  }

  const closeMobileSidebar = () => {
    if (!appShell) return;
    appShell.classList.remove("sidebar-open-mobile");
  };

  if (sidebarMobileToggle) {
    sidebarMobileToggle.addEventListener("click", () => {
      if (!appShell) return;
      appShell.classList.add("sidebar-open-mobile");
    });
  }

  if (sidebarOverlay) {
    sidebarOverlay.addEventListener("click", closeMobileSidebar);
  }

  window.addEventListener("resize", () => {
    if (!appShell) return;
    if (window.matchMedia("(min-width: 851px)").matches) {
      appShell.classList.remove("sidebar-open-mobile");
      const collapsedSaved = localStorage.getItem("studyflow-sidebar-collapsed") === "1";
      appShell.classList.toggle("sidebar-collapsed", collapsedSaved);
    } else {
      appShell.classList.remove("sidebar-collapsed");
    }
  });

  const savedTheme = localStorage.getItem("studyflow-theme");
  if (savedTheme) {
    root.setAttribute("data-theme", savedTheme);
  }

  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const current = root.getAttribute("data-theme") || "light";
      const next = current === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      localStorage.setItem("studyflow-theme", next);
    });
  }

  const dashboardData = window.studyAnalytics;
  const renderChart = (canvasId, config) => {
    const canvas = document.getElementById(canvasId);
    if (!canvas || !window.Chart) {
      return;
    }
    new Chart(canvas, config);
  };

  if (dashboardData) {
    renderChart("dailyWeeklyChart", {
      type: "line",
      data: {
        labels: dashboardData.daily_hours.labels,
        datasets: [
          {
            label: "Daily Hours",
            data: dashboardData.daily_hours.values,
            borderColor: "#D98C3F",
            backgroundColor: "rgba(217, 140, 63, 0.18)",
            fill: true,
            tension: 0.35,
          },
          {
            label: "Weekly Trend",
            data: dashboardData.weekly_hours.values,
            borderColor: "#E6B980",
            backgroundColor: "rgba(230, 185, 128, 0.22)",
            fill: true,
            tension: 0.35,
          },
        ],
      },
      options: { responsive: true, plugins: { legend: { position: "bottom" } }, scales: { y: { beginAtZero: true } } },
    });

    renderChart("subjectChart", {
      type: "pie",
      data: {
        labels: dashboardData.subject_distribution.labels,
        datasets: [{ data: dashboardData.subject_distribution.values, backgroundColor: ["#D98C3F", "#E6B980", "#F2CFA7", "#C97B39", "#F7DDB6"] }],
      },
      options: { responsive: true, plugins: { legend: { position: "bottom" } } },
    });

    renderChart("taskChart", {
      type: "bar",
      data: {
        labels: dashboardData.task_completion.labels,
        datasets: [{ data: dashboardData.task_completion.values, backgroundColor: ["#D98C3F", "#E6B980"], borderRadius: 10 }],
      },
      options: { responsive: true, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } },
    });
  }

  document.querySelectorAll(".task-check-toggle").forEach((checkbox) => {
    checkbox.addEventListener("change", () => {
      const form = checkbox.closest("form");
      if (form) {
        form.submit();
      }
    });
  });

  // Render 7-day study chart if present.
  const chartCanvas = document.getElementById("studyChart");
  if (chartCanvas && window.Chart) {
    const labels = JSON.parse(chartCanvas.dataset.labels || "[]");
    const values = JSON.parse(chartCanvas.dataset.values || "[]");

    new Chart(chartCanvas, {
      type: "bar",
      data: {
        labels,
        datasets: [{
          label: "Hours",
          data: values,
          borderWidth: 0,
          backgroundColor: ["#E6B980", "#DEA86C", "#DCA060", "#D98C3F", "#C97B39", "#B36B31", "#9D5D2B"],
          borderRadius: 8,
        }],
      },
      options: {
        responsive: true,
        plugins: {
          legend: { display: false },
        },
        scales: {
          y: { beginAtZero: true },
        },
      },
    });
  }

  // Pomodoro 25-minute timer with backend completion tracking.
  const pomodoroTime = document.getElementById("pomodoroTime");
  const startBtn = document.getElementById("pomodoroStart");
  const pauseBtn = document.getElementById("pomodoroPause");
  const resetBtn = document.getElementById("pomodoroReset");
  const pomodoroCard = document.getElementById("pomodoroCard");

  if (pomodoroTime && startBtn && pauseBtn && resetBtn && pomodoroCard) {
    const defaultSeconds = 25 * 60;
    let secondsLeft = defaultSeconds;
    let timerId = null;

    const formatTime = (seconds) => {
      const mins = Math.floor(seconds / 60).toString().padStart(2, "0");
      const secs = (seconds % 60).toString().padStart(2, "0");
      return `${mins}:${secs}`;
    };

    const render = () => {
      pomodoroTime.textContent = formatTime(secondsLeft);
    };

    const onComplete = async () => {
      if (timerId) {
        clearInterval(timerId);
        timerId = null;
      }
      alert("Pomodoro complete. Great work!");

      try {
        const url = pomodoroCard.dataset.completeUrl;
        await fetch(url, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
        });
      } catch (e) {
        console.error("Pomodoro save failed", e);
      }
    };

    startBtn.addEventListener("click", () => {
      if (timerId) return;
      timerId = setInterval(() => {
        secondsLeft -= 1;
        render();
        if (secondsLeft <= 0) {
          secondsLeft = 0;
          render();
          onComplete();
        }
      }, 1000);
    });

    pauseBtn.addEventListener("click", () => {
      if (timerId) {
        clearInterval(timerId);
        timerId = null;
      }
    });

    resetBtn.addEventListener("click", () => {
      if (timerId) {
        clearInterval(timerId);
        timerId = null;
      }
      secondsLeft = defaultSeconds;
      render();
    });

    render();
  }
});
