/*
 * Data of the Reports screen.
 *
 * loadReports() gives { sample, sessions, doubts }. Until the classroom events API is
 * connected (M2-G06) it returns sample sessions, and the page says so. The API has to
 * return the same shape; event names are those of shared/event-schema.json.
 *
 *   session: { id, course, lesson, started_at, ended_at, students, events: { hand_raise, speaking, mobile_phone } }
 *   doubt:   { id, session_id, topic, question, answer, asked_at }      answer is null when the AI could not answer
 */
export const EVENTS = {
  hand_raise: { label: "Hand raise", color: "#6366f1" },
  speaking: { label: "Speaking", color: "#059669" },
  mobile_phone: { label: "Possible phone use", color: "#dc2626" },
};

/* [days ago, hour, minutes, course, lesson, students, hand raises, speaking, phone] */
const SESSIONS = [
  [16, 10, 42, "Operating Systems", "Concept of Operating Systems", 34, 6, 9, 2],
  [15, 11, 38, "Python Programming", "Variables", 31, 9, 5, 1],
  [14, 10, 45, "Operating Systems", "Types of Operating Systems", 35, 8, 7, 3],
  [11, 14, 36, "Computer Networks", "OSI Model", 29, 11, 12, 4],
  [10, 11, 40, "Python Programming", "If statements", 32, 7, 6, 0],
  [9, 10, 44, "Operating Systems", "OS Services", 33, 10, 8, 2],
  [8, 14, 41, "Computer Networks", "IP Addressing", 30, 14, 9, 3],
  [7, 11, 39, "Python Programming", "Loops", 31, 12, 7, 1],
  [4, 10, 46, "Operating Systems", "Process states", 34, 9, 11, 1],
  [3, 14, 37, "Computer Networks", "TCP and UDP", 28, 13, 6, 2],
  [2, 11, 43, "Python Programming", "Functions", 33, 10, 4, 1],
  [1, 10, 45, "Operating Systems", "CPU Scheduling", 35, 15, 10, 2],
];
/* [session number, minute, topic, question, answer] */
const DOUBTS = [
  [1, 14, "Concept of Operating Systems", "Can a computer work without an operating system?", "It can switch on, but you cannot run normal programs. The operating system shares the processor, memory and devices between them."],
  [2, 21, "Variables", "Can I change the type of a variable later?", "Yes. In Python the name can point to a new value of another type, for example x = 5 and later x = \"five\"."],
  [3, 30, "Types of Operating Systems", "Is Android a real-time operating system?", "No. Android is a mobile operating system. A real-time system must answer within a fixed time, as in an airbag."],
  [4, 9, "OSI Model", "Why do we need seven layers?", "Each layer does one job. So one layer can change without changing the others."],
  [4, 25, "OSI Model", "In which layer does a router work?", "A router works in layer 3, the network layer, because it uses IP addresses."],
  [6, 18, "OS Services", "What is the difference between a service and a system call?", "A service is what the system offers, such as file handling. A system call is how a program asks for it."],
  [7, 12, "IP Addressing", "Why does IPv6 exist?", "IPv4 has about 4.3 billion addresses, which is not enough. IPv6 has far more."],
  [7, 20, "IP Addressing", "What does the subnet mask do?", "It shows which part of the address is the network and which part is the computer."],
  [7, 33, "IP Addressing", "Is 192.168.1.1 a public address?", "No. It is a private address, used inside a home or a college network."],
  [8, 22, "Loops", "When should I use while instead of for?", "Use for when you know what to go through. Use while when you repeat until a condition changes."],
  [8, 31, "Loops", "How do I stop an endless loop?", "Press Ctrl+C. Then check that something inside the loop makes the condition false."],
  [9, 27, "Process states", "Why does a process wait?", "It needs something that is not ready, such as data from the disk or a key press."],
  [10, 16, "TCP and UDP", "Which one do video calls use?", "Mostly UDP. A small loss is better than a delay in a call."],
  [11, 19, "Functions", "What is the difference between print and return?", "print shows a value on the screen. return gives the value back to the code that called the function."],
  [12, 11, "CPU Scheduling", "What is a time quantum?", "It is the short time each process gets in Round Robin before the next one runs."],
  [12, 24, "CPU Scheduling", "Which scheduling algorithm is the best?", "There is no single best one. Shortest Job First gives a low waiting time, Round Robin is fair for many users."],
  [12, 35, "CPU Scheduling", "Can two processes have the same priority?", null],
  [12, 40, "CPU Scheduling", "What is starvation?", "A process with low priority waits for a very long time because others always go first."],
];

function sampleReports(today = new Date()) {
  const at = (daysAgo, hour, minute) => new Date(today.getFullYear(), today.getMonth(), today.getDate() - daysAgo, hour, minute);
  const sessions = SESSIONS.map(([days, hour, minutes, course, lesson, students, hand_raise, speaking, mobile_phone], i) => ({
    id: `S${i + 1}`, course, lesson, students, started_at: at(days, hour, 0).toISOString(), ended_at: at(days, hour, minutes).toISOString(),
    events: { hand_raise, speaking, mobile_phone },
  }));
  const doubts = DOUBTS.map(([number, minute, topic, question, answer], i) => ({
    id: `D${i + 1}`, session_id: `S${number}`, topic, question, answer, asked_at: at(SESSIONS[number - 1][0], SESSIONS[number - 1][1], minute).toISOString(),
  }));
  return { sample: true, sessions, doubts };
}

export async function loadReports() {
  return sampleReports();
}

/* Local calendar day as YYYY-MM-DD, the format of <input type="date">. */
export function dayOf(iso) {
  const d = new Date(iso);
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");
}

/* sessions: match course and dates. chosen and doubts: also limited to one session, when it is given. */
export function filterReports({ sessions, doubts }, { course = "", from = "", to = "", session = "" } = {}) {
  const inRange = sessions
    .filter((s) => (!course || s.course === course) && (!from || dayOf(s.started_at) >= from) && (!to || dayOf(s.started_at) <= to))
    .sort((a, b) => (a.started_at < b.started_at ? 1 : -1));
  const one = inRange.find((s) => s.id === session);
  const chosen = one ? [one] : inRange;
  const ids = new Set(chosen.map((s) => s.id));
  return { sessions: inRange, chosen, doubts: doubts.filter((d) => ids.has(d.session_id)).sort((a, b) => (a.asked_at < b.asked_at ? 1 : -1)) };
}

export function totalsOf(sessions) {
  const totals = Object.fromEntries(Object.keys(EVENTS).map((kind) => [kind, 0]));
  for (const s of sessions) for (const kind of Object.keys(totals)) totals[kind] += s.events[kind] || 0;
  return totals;
}

/* [[topic, count], ...], most doubts first */
export function doubtsByTopic(doubts) {
  const count = new Map();
  for (const d of doubts) count.set(d.topic, (count.get(d.topic) || 0) + 1);
  return [...count].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
}
