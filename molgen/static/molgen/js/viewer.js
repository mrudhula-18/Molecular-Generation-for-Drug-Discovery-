// Get CSRF token from cookie
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

async function generateMolecule() {
    const input = document.getElementById("input_text").value.trim();
    if (!input) return;

    const formData = new URLSearchParams();
    formData.append("input_text", input);

    const csrftoken = getCookie('csrftoken');

    const res = await fetch("/generate/", {
        method: "POST",
        headers: {
            "Content-Type": "application/x-www-form-urlencoded",
            "X-CSRFToken": csrftoken
        },
        body: formData.toString()
    });

    const data = await res.json();

    const statusDiv = document.getElementById("status");
    const propsDiv = document.getElementById("props");
    const viewerDiv = document.getElementById("viewer");

    if (!data.success) {
        statusDiv.textContent = " " + data.message;
        propsDiv.textContent = "";
        viewerDiv.innerHTML = ""; // clear viewer
        return;
    }

    statusDiv.textContent = "Molecule generated!";
    propsDiv.textContent = JSON.stringify(data.properties, null, 2);

    // Clear previous molecule
    viewerDiv.innerHTML = "";

    // Create viewer inside the div
    const viewer = $3Dmol.createViewer(viewerDiv, {
        backgroundColor: "white",
        defaultcolors: $3Dmol.rasmolElementColors
    });

    viewer.addModel(data.molblock, "mol");
    viewer.setStyle({}, { stick: {} });
    viewer.zoomTo();
    viewer.render();

}
