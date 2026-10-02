"use strict";

/**
 * Initialize method-specific field visibility for an entrance receipt form.
 * @param {HTMLFormElement} form
 * @returns {void}
 */
function initializeEntranceEvidenceForm(form) {
  const method = form.querySelector("[name=method]");
  if (!(method instanceof HTMLSelectElement)) return;

  const groups = form.querySelectorAll("[data-entrance-methods]");

  /** Update field visibility and disable inputs for other methods. */
  function updateFields() {
    groups.forEach(function (group) {
      const visible = (group.dataset.entranceMethods || "")
        .split(/\s+/)
        .includes(method.value);
      group.hidden = !visible;
      group.querySelectorAll("input, select, textarea").forEach(function (input) {
        input.disabled = !visible;
      });
    });
  }

  method.addEventListener("change", updateFields);
  updateFields();
}

document
  .querySelectorAll("form[data-entrance-evidence]")
  .forEach(initializeEntranceEvidenceForm);
