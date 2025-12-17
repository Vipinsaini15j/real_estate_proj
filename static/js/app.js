// ================== AUTH HELPERS ==================
function getToken() {
  return localStorage.getItem("token");
}

function logout() {
  localStorage.removeItem("token");
  window.location.href = "/static/login.html";
}

// ================== LOGIN ==================
async function loginUser() {
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  const msg = document.getElementById("msg");

  msg.innerText = "";

  const res = await fetch("/login", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      email: email,
      password: password
    })
  });

  const data = await res.json();

  if (res.ok) {
    localStorage.setItem("token", data.access_token);
    localStorage.setItem("role", data.role);
    window.location.href = "/static/index.html";
  } else {
    msg.innerText = data.detail || "Login failed";
  }
}


// ================== REGISTER ==================
async function registerUser(e) {
  e.preventDefault();

  const name = document.getElementById("name").value;
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;
  const role = document.getElementById("role").value;

  const res = await fetch("/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email, password, role })
  });

  if (!res.ok) {
    alert("Registration failed");
    return;
  }

  alert("Registered successfully");
  window.location.href = "/static/login.html";
}

// ================== ADD PROPERTY ==================
async function addProperty(e) {
  e.preventDefault();

  const token = getToken();
  if (!token) {
    alert("Please login first");
    window.location.href = "/static/login.html";
    return;
  }

  const formData = new FormData(document.getElementById("propertyForm"));

  const res = await fetch("/properties", {
    method: "POST",
    headers: {
      "Authorization": "Bearer " + token
    },
    body: formData
  });

  if (res.status === 401) {
    alert("Unauthorized. Login again.");
    logout();
    return;
  }

  if (!res.ok) {
    alert("Failed to add property");
    return;
  }

  window.location.href = "/static/index.html";
}

// ================== LOAD PROPERTIES ==================
async function loadProperties() {
  const container = document.getElementById("propertyList");
  if (!container) return;

  const res = await fetch("/properties");
  const properties = await res.json();

  container.innerHTML = "";

  properties.forEach(p => {
    container.innerHTML += `
      <div class="col-md-4">
        <div class="card shadow-sm">
          <img src="/static/uploads/${p.image || "no-image.png"}" class="card-img-top">
          <div class="card-body">
            <h5>${p.title}</h5>
            <p>${p.location}</p>
            <p>₹${p.price}</p>
            <a href="property_details.html?id=${p.id}" class="btn btn-primary btn-sm">View</a>
          </div>
        </div>
      </div>
    `;
  });
}

// ================== DELETE PROPERTY ==================
async function deleteProperty(id) {
  const token = getToken();
  if (!token) return alert("Login required");

  if (!confirm("Delete this property?")) return;

  const res = await fetch(`/properties/${id}`, {
    method: "DELETE",
    headers: {
      "Authorization": "Bearer " + token
    }
  });

  if (res.status === 401) {
    alert("Unauthorized");
    logout();
    return;
  }

  window.location.reload();
}

// ================== AUTO LOAD ==================
document.addEventListener("DOMContentLoaded", loadProperties);
