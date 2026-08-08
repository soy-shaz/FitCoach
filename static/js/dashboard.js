const state = {
    workouts: [],
    generatedWorkout: null,
    manualExercises: [],
    editingWorkoutId: null,
};

const qs = (selector) => document.querySelector(selector);
const qsa = (selector) => [...document.querySelectorAll(selector)];

function showMessage(element, text, isError = false) {
    element.textContent = text;
    element.classList.toggle("error", isError);
}

async function requestJson(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json().catch(() => ({}));
    if (response.status === 401) {
        window.location.href = "/login";
        throw new Error("Debe iniciar sesiÃ³n.");
    }
    if (!response.ok) throw new Error(data.error || "OcurriÃ³ un error inesperado.");
    return data;
}

function openSection(sectionId) {
    qsa(".app-section").forEach((section) => section.classList.remove("active"));
    qsa(".nav-item").forEach((button) => {
        button.classList.toggle("active", button.dataset.section === sectionId);
    });
    qs(`#${sectionId}`).classList.add("active");
    document.body.classList.remove("sidebar-open");

    if (sectionId === "routines") loadWorkouts();
    if (sectionId === "training") prepareTrainingForm();
    if (sectionId === "progress") loadProgress();
    if (sectionId === "overview") loadDashboard();
}

qsa("[data-section]").forEach((button) =>
    button.addEventListener("click", () => openSection(button.dataset.section))
);
qsa("[data-open-section]").forEach((button) =>
    button.addEventListener("click", () => openSection(button.dataset.openSection))
);

qs("#menu-toggle").addEventListener("click", () =>
    document.body.classList.toggle("sidebar-open")
);

qs("#logout-button").addEventListener("click", async () => {
    const data = await requestJson("/api/logout", {method: "POST"});
    window.location.href = data.redirect;
});

async function loadDashboard() {
    const data = await requestJson("/api/dashboard");
    qs("#stat-workouts").textContent = data.stats.workouts;
    qs("#stat-logs").textContent = data.stats.training_logs;
    qs("#stat-minutes").textContent = data.stats.minutes;
    qs("#stat-max-weight").textContent = `${Number(data.stats.max_weight).toFixed(1)} kg`;

    qs("#recent-workouts").innerHTML = data.recent_workouts.length
        ? data.recent_workouts.map((workout) => `
            <div class="compact-item">
                <div>
                    <strong>${escapeHtml(workout.name)}</strong>
                    <small>${escapeHtml(workout.goal)} Â· ${workout.duration_minutes} min Â· ${escapeHtml(workout.cycle)}</small>
                </div>
                <span class="source-badge">${workout.source === "api" ? "API" : "Manual"}</span>
            </div>
        `).join("")
        : `<div class="empty-state">AÃºn no tienes rutinas guardadas.</div>`;
}

function workoutRules(goal, cycle) {
    const base = {
        Hipertrofia: {sets: 3, repetitions: "8-12", rest: 75},
        Fuerza: {sets: 4, repetitions: "4-6", rest: 120},
        Resistencia: {sets: 3, repetitions: "15-20", rest: 45},
        Movilidad: {sets: 2, repetitions: "8-10 controladas", rest: 30},
    }[goal] || {sets: 3, repetitions: "10-12", rest: 60};

    if (cycle === "Descarga") return {...base, sets: Math.max(2, base.sets - 1)};
    if (cycle === "Recarga") return {...base, sets: base.sets + 1};
    return base;
}

function exerciseCount(duration, cycle) {
    const normal = {20: 3, 30: 4, 45: 5, 60: 6}[duration] || 4;
    if (cycle === "Descarga") return Math.max(2, normal - 1);
    if (cycle === "Recarga") return normal + 1;
    return normal;
}

qs("#generator-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = qs("#generator-message");
    showMessage(message, "Consultando wger...");

    const name = qs("#gen-name").value.trim();
    const goal = qs("#gen-goal").value;
    const muscle = qs("#gen-muscle").value;
    const equipment = qs("#gen-equipment").value;
    const duration = Number(qs("#gen-duration").value);
    const dayLabel = qs("#gen-day").value;
    const cycle = qs("#gen-cycle").value;

    try {
        const params = new URLSearchParams({muscle});
        if (equipment) params.set("equipment", equipment);
        const data = await requestJson(`/api/exercises?${params}`);
        const rules = workoutRules(goal, cycle);
        const count = exerciseCount(duration, cycle);

        const exercises = data.results.slice(0, count).map((exercise) => ({
            external_id: exercise.external_id,
            name: exercise.name,
            muscles: exercise.muscles.join(", "),
            equipment: exercise.equipment.join(", "),
            sets: rules.sets,
            repetitions: rules.repetitions,
            rest_seconds: rules.rest,
            description: exercise.description,
        }));

        state.generatedWorkout = {
            name,
            day_label: dayLabel,
            goal,
            muscle,
            equipment,
            duration_minutes: duration,
            cycle,
            source: "api",
            exercises,
        };

        renderGeneratedWorkout();
        showMessage(message, `${exercises.length} ejercicios compatibles seleccionados.`);
    } catch (error) {
        state.generatedWorkout = null;
        qs("#generated-exercises").innerHTML = "";
        qs("#save-generated").classList.add("hidden");
        showMessage(message, error.message, true);
    }
});

function renderGeneratedWorkout() {
    const workout = state.generatedWorkout;
    qs("#generated-summary").classList.remove("empty-state");
    qs("#generated-summary").innerHTML = `
        <strong>${escapeHtml(workout.name)}</strong>
        <span>${escapeHtml(workout.goal)} Â· ${workout.duration_minutes} min Â· ${escapeHtml(workout.cycle)}</span>
    `;
    qs("#generated-exercises").innerHTML = workout.exercises.map((exercise, index) => `
        <article class="exercise-card">
            <span class="exercise-number">${String(index + 1).padStart(2, "0")}</span>
            <div>
                <h3>${escapeHtml(exercise.name)}</h3>
                <p><strong>${exercise.sets} series</strong> Â· ${escapeHtml(exercise.repetitions)} reps Â· ${exercise.rest_seconds}s descanso</p>
                <small>${escapeHtml(exercise.equipment || "Sin equipo")} Â· ${escapeHtml(exercise.muscles)}</small>
            </div>
        </article>
    `).join("");
    qs("#save-generated").classList.remove("hidden");
}

qs("#save-generated").addEventListener("click", async () => {
    if (!state.generatedWorkout) return;
    try {
        await requestJson("/api/workouts", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(state.generatedWorkout),
        });
        showMessage(qs("#generator-message"), "Rutina guardada correctamente.");
        await loadDashboard();
    } catch (error) {
        showMessage(qs("#generator-message"), error.message, true);
    }
});

qs("#add-manual-exercise").addEventListener("click", () => {
    const name = qs("#manual-exercise-name").value.trim();
    const sets = Number(qs("#manual-sets").value);
    const repetitions = qs("#manual-reps").value.trim();
    const restSeconds = Number(qs("#manual-rest").value);

    if (!name || !sets || !repetitions || restSeconds < 0) {
        showMessage(qs("#manual-message"), "Completa correctamente los datos del ejercicio.", true);
        return;
    }

    state.manualExercises.push({
        external_id: "",
        name,
        muscles: "",
        equipment: "",
        sets,
        repetitions,
        rest_seconds: restSeconds,
    });

    qs("#manual-exercise-name").value = "";
    renderManualExercises();
    showMessage(qs("#manual-message"), "");
});

function renderManualExercises() {
    qs("#manual-exercise-list").innerHTML = state.manualExercises.length
        ? state.manualExercises.map((exercise, index) => `
            <article class="exercise-card">
                <span class="exercise-number">${String(index + 1).padStart(2, "0")}</span>
                <div>
                    <h3>${escapeHtml(exercise.name)}</h3>
                    <p>${exercise.sets} series Â· ${escapeHtml(exercise.repetitions)} reps Â· ${exercise.rest_seconds}s</p>
                </div>
                <button class="icon-button danger-text" type="button" data-remove-manual="${index}">Ã—</button>
            </article>
        `).join("")
        : `<div class="empty-state">Agrega al menos un ejercicio.</div>`;

    qsa("[data-remove-manual]").forEach((button) =>
        button.addEventListener("click", () => {
            state.manualExercises.splice(Number(button.dataset.removeManual), 1);
            renderManualExercises();
        })
    );
}

qs("#manual-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = qs("#manual-message");

    const payload = {
        name: qs("#manual-name").value.trim(),
        day_label: qs("#manual-day").value,
        goal: qs("#manual-goal").value,
        muscle: "",
        equipment: "",
        duration_minutes: Number(qs("#manual-duration").value),
        cycle: qs("#manual-cycle").value,
        source: "manual",
        exercises: state.manualExercises,
    };

    if (!payload.exercises.length) {
        showMessage(message, "Agrega al menos un ejercicio.", true);
        return;
    }

    try {
        const isEditing = Boolean(state.editingWorkoutId);
        await requestJson(isEditing ? `/api/workouts/${state.editingWorkoutId}` : "/api/workouts", {
            method: isEditing ? "PUT" : "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify(payload),
        });

        resetManualForm();
        showMessage(message, isEditing ? "Rutina actualizada." : "Rutina manual guardada.");
        await loadDashboard();
    } catch (error) {
        showMessage(message, error.message, true);
    }
});

function resetManualForm() {
    state.manualExercises = [];
    state.editingWorkoutId = null;
    qs("#manual-workout-id").value = "";
    qs("#manual-form").reset();
    qs("#manual-duration").value = 45;
    qs("#manual-sets").value = 3;
    qs("#manual-reps").value = "10-12";
    qs("#manual-rest").value = 60;
    qs("#cancel-edit").classList.add("hidden");
    renderManualExercises();
}

qs("#cancel-edit").addEventListener("click", resetManualForm);

async function loadWorkouts() {
    const data = await requestJson("/api/workouts");
    state.workouts = data.results;

    qs("#workout-list").innerHTML = state.workouts.length
        ? state.workouts.map((workout) => `
            <article class="workout-card">
                <div class="workout-card-top">
                    <span class="source-badge">${workout.source === "api" ? "Generada con API" : "Manual"}</span>
                    <button class="icon-button danger-text" data-delete-workout="${workout.id}">Ã—</button>
                </div>
                <h2>${escapeHtml(workout.name)}</h2>
                <p>${escapeHtml(workout.day_label)} Â· ${escapeHtml(workout.goal)} Â· ${workout.duration_minutes} min</p>
                <div class="tag-row"><span>${escapeHtml(workout.cycle)}</span><span>${workout.exercises.length} ejercicios</span></div>
                <ol>${workout.exercises.map((exercise) => `<li>${escapeHtml(exercise.name)} â€” ${exercise.sets} Ã— ${escapeHtml(exercise.repetitions)}</li>`).join("")}</ol>
                <div class="card-actions">
                    <button class="button button-secondary" data-register-workout="${workout.id}">Registrar</button>
                    ${workout.source === "manual" ? `<button class="button button-ghost" data-edit-workout="${workout.id}">Editar</button>` : ""}
                </div>
            </article>
        `).join("")
        : `<div class="empty-state wide-empty">TodavÃ­a no tienes rutinas guardadas.</div>`;

    qsa("[data-delete-workout]").forEach((button) =>
        button.addEventListener("click", () => deleteWorkout(Number(button.dataset.deleteWorkout)))
    );
    qsa("[data-register-workout]").forEach((button) =>
        button.addEventListener("click", async () => {
            openSection("training");
            await prepareTrainingForm(Number(button.dataset.registerWorkout));
        })
    );
    qsa("[data-edit-workout]").forEach((button) =>
        button.addEventListener("click", () => editWorkout(Number(button.dataset.editWorkout)))
    );
}

async function deleteWorkout(id) {
    if (!confirm("Â¿Eliminar esta rutina?")) return;
    await requestJson(`/api/workouts/${id}`, {method: "DELETE"});
    await loadWorkouts();
    await loadDashboard();
}

function editWorkout(id) {
    const workout = state.workouts.find((item) => item.id === id);
    if (!workout) return;

    state.editingWorkoutId = workout.id;
    state.manualExercises = workout.exercises.map((exercise) => ({
        external_id: exercise.external_id,
        name: exercise.name,
        muscles: exercise.muscles,
        equipment: exercise.equipment,
        sets: exercise.sets,
        repetitions: exercise.repetitions,
        rest_seconds: exercise.rest_seconds,
    }));

    qs("#manual-name").value = workout.name;
    qs("#manual-day").value = workout.day_label;
    qs("#manual-goal").value = workout.goal;
    qs("#manual-cycle").value = workout.cycle;
    qs("#manual-duration").value = workout.duration_minutes;
    qs("#cancel-edit").classList.remove("hidden");
    renderManualExercises();
    openSection("manual");
}

async function prepareTrainingForm(selectedWorkoutId = null) {
    const data = await requestJson("/api/workouts");
    state.workouts = data.results;
    const select = qs("#training-workout");

    select.innerHTML = state.workouts.length
        ? state.workouts.map((workout) => `<option value="${workout.id}">${escapeHtml(workout.name)} Â· ${escapeHtml(workout.day_label)}</option>`).join("")
        : `<option value="">Primero crea una rutina</option>`;

    if (selectedWorkoutId) select.value = String(selectedWorkoutId);
    qs("#training-date").value = new Date().toISOString().slice(0, 10);
    updateTrainingExercises();
}

qs("#training-workout").addEventListener("change", updateTrainingExercises);

function updateTrainingExercises() {
    const workout = state.workouts.find((item) => item.id === Number(qs("#training-workout").value));
    qs("#training-exercise").innerHTML = workout
        ? workout.exercises.map((exercise) => `<option>${escapeHtml(exercise.name)}</option>`).join("")
        : `<option value="">Sin ejercicios</option>`;
}

qs("#training-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const workout = state.workouts.find((item) => item.id === Number(qs("#training-workout").value));
    if (!workout) {
        showMessage(qs("#training-message"), "Primero selecciona una rutina vÃ¡lida.", true);
        return;
    }

    try {
        await requestJson("/api/training-logs", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                workout_id: workout.id,
                workout_name: workout.name,
                training_date: qs("#training-date").value,
                exercise_name: qs("#training-exercise").value,
                weight_kg: Number(qs("#training-weight").value),
                repetitions: Number(qs("#training-reps").value),
                duration_minutes: Number(qs("#training-duration").value),
                notes: qs("#training-notes").value.trim(),
            }),
        });
        showMessage(qs("#training-message"), "Entrenamiento registrado correctamente.");
        qs("#training-weight").value = "";
        qs("#training-reps").value = "";
        qs("#training-notes").value = "";
        await loadDashboard();
    } catch (error) {
        showMessage(qs("#training-message"), error.message, true);
    }
});

qs("#progress-form").addEventListener("submit", (event) => {
    event.preventDefault();
    loadProgress();
});

async function loadProgress() {
    const params = new URLSearchParams();
    const exercise = qs("#filter-exercise").value.trim();
    const from = qs("#filter-from").value;
    const to = qs("#filter-to").value;
    if (exercise) params.set("exercise", exercise);
    if (from) params.set("from", from);
    if (to) params.set("to", to);

    const data = await requestJson(`/api/training-logs?${params}`);
    const summary = data.summary;

    qs("#progress-initial").textContent = summary.initial_weight === null ? "â€”" : `${summary.initial_weight.toFixed(1)} kg`;
    qs("#progress-current").textContent = summary.current_weight === null ? "â€”" : `${summary.current_weight.toFixed(1)} kg`;
    qs("#progress-difference").textContent = summary.difference === null ? "â€”" : `${summary.difference >= 0 ? "+" : ""}${summary.difference.toFixed(1)} kg`;
    qs("#progress-minutes").textContent = summary.total_minutes;

    renderProgressChart(data.results);
    renderHistoryTable(data.results);
}

function renderProgressChart(logs) {
    const chart = qs("#progress-chart");
    if (!logs.length) {
        chart.innerHTML = `<div class="empty-state">No hay datos para mostrar.</div>`;
        return;
    }

    const max = Math.max(...logs.map((log) => Number(log.weight_kg)), 1);
    chart.innerHTML = logs.map((log) => {
        const height = Math.max(12, (Number(log.weight_kg) / max) * 190);
        return `
            <div class="bar-item">
                <div class="bar" style="height:${height}px"><span>${Number(log.weight_kg).toFixed(1)}</span></div>
                <small>${formatDate(log.training_date)}</small>
            </div>
        `;
    }).join("");
}

function renderHistoryTable(logs) {
    qs("#history-table").innerHTML = logs.length
        ? logs.slice().reverse().map((log) => `
            <tr>
                <td>${formatDate(log.training_date)}</td>
                <td>${escapeHtml(log.workout_name)}</td>
                <td>${escapeHtml(log.exercise_name)}</td>
                <td>${Number(log.weight_kg).toFixed(1)} kg</td>
                <td>${log.repetitions}</td>
                <td>${log.duration_minutes} min</td>
                <td><button class="icon-button danger-text" data-delete-log="${log.id}">Ã—</button></td>
            </tr>
        `).join("")
        : `<tr><td colspan="7">No hay registros para mostrar.</td></tr>`;

    qsa("[data-delete-log]").forEach((button) =>
        button.addEventListener("click", async () => {
            await requestJson(`/api/training-logs/${button.dataset.deleteLog}`, {method: "DELETE"});
            await loadProgress();
            await loadDashboard();
        })
    );
}

qs("#nutrition-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const query = qs("#food-query").value.trim();
    const message = qs("#nutrition-message");
    showMessage(message, "Consultando USDA FoodData Central...");
    qs("#nutrition-results").innerHTML = "";

    try {
        const data = await requestJson(`/api/nutrition?query=${encodeURIComponent(query)}`);
        qs("#nutrition-results").innerHTML = data.results.map((food) => `
            <article class="nutrition-card">
                <small>${escapeHtml(food.brand || food.data_type || "USDA")}</small>
                <h3>${escapeHtml(food.description)}</h3>
                <div class="nutrient-grid">
                    <span><strong>${food.calories_kcal ?? "N/D"}</strong><small>kcal</small></span>
                    <span><strong>${food.protein_g ?? "N/D"} g</strong><small>ProteÃ­na</small></span>
                    <span><strong>${food.carbohydrates_g ?? "N/D"} g</strong><small>Carbohidratos</small></span>
                    <span><strong>${food.fat_g ?? "N/D"} g</strong><small>Grasa</small></span>
                </div>
            </article>
        `).join("");
        showMessage(message, `${data.count} resultados encontrados.`);
    } catch (error) {
        showMessage(message, error.message, true);
    }
});

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (character) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
    }[character]));
}

function formatDate(value) {
    if (!value) return "";
    const [year, month, day] = value.split("-");
    return `${day}/${month}/${year}`;
}

renderManualExercises();
loadDashboard();

