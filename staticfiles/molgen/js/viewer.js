document.getElementById("molForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const input = document.getElementById("input_text").value;
      document.getElementById("status").textContent = "🔄 Generating molecule...";
      
      const res = await fetch("/generate/", {
          method: "POST",
          headers: {"Content-Type": "application/x-www-form-urlencoded"},
          body: "input_text=" + encodeURIComponent(input)
      });

      const data = await res.json();

      if (!data.success) {
          document.getElementById("status").textContent = "❌ " + data.message;
          return;
      }

      document.getElementById("status").textContent = "✅ Molecule generated!";
      document.getElementById("props").textContent = JSON.stringify(data.properties, null, 2);

      const viewer = $3Dmol.createViewer("viewer", {backgroundColor:"white"});
      viewer.addModel(data.molblock, "mol");
      viewer.setStyle({}, {stick:{}});
      viewer.zoomTo();
      viewer.render();
});
