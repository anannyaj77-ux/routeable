
// ========================================
// ROUTEABLE - INTERACTIVE MAP
// ========================================

const mapElement = document.getElementById("map");
const searchInput = document.getElementById("locationSearch");
const searchButton = document.getElementById("searchButton");
const currentLocationButton = document.getElementById("currentLocationButton");
const placeDetails = document.getElementById("placeDetails");

const routeStartInput = document.getElementById("routeStart");
const routeDestinationInput = document.getElementById("routeDestination");
const getRouteButton = document.getElementById("getRouteButton");
const routeStatus = document.getElementById("routeStatus");

if (mapElement && typeof L !== "undefined") {

    // 1. Initialize map
    const map = L.map("map", {
        keyboard: true,
        scrollWheelZoom: false
    }).setView([20.5937, 78.9629], 5);

    // 2. OpenStreetMap tiles
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);

    // 3. Map variables
    let destinationMarkers = [];
    let currentLocationMarker = null;
    let currentLocationCircle = null;
    let routeLayer = null;
    let routeMarkers = null;
    let lastSearchTime = 0;

    // 4. Search status
    const statusMessage = document.createElement("p");
    statusMessage.id = "searchStatus";
    statusMessage.style.marginTop = "12px";
    statusMessage.style.fontSize = "14px";
    statusMessage.style.color = "#1769aa";

    const searchBox = document.querySelector(".search-box");

    if (searchBox) {
        searchBox.insertAdjacentElement("afterend", statusMessage);
    }

    // 5. Search result selector
    const resultSelector = document.createElement("select");
    resultSelector.id = "searchResults";
    resultSelector.style.display = "none";
    resultSelector.style.width = "100%";
    resultSelector.style.padding = "12px";
    resultSelector.style.marginTop = "12px";
    resultSelector.style.borderRadius = "8px";
    resultSelector.style.border = "1px solid #cbd5e1";

    if (searchBox) {
        searchBox.insertAdjacentElement("afterend", resultSelector);
    }

    // 6. Prevent HTML injection
    function escapeHTML(value) {
        return String(value).replace(/[&<>"']/g, character => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[character]);
    }

    // 7. Accessibility status
    function getAccessibilityStatus(value) {

        if (value === undefined || value === null || value === "") {
            return "Not listed in OpenStreetMap";
        }

        const status = String(value).toLowerCase();

        if (status === "yes") return "Marked available in OpenStreetMap";
        if (status === "no") return "Marked unavailable in OpenStreetMap";
        if (status === "limited") return "Limited access reported in OpenStreetMap";
        if (status === "designated") return "Designated access in OpenStreetMap";
        if (status === "unknown") return "Unknown";

        return escapeHTML(value);
    }

    // 8. Save selected place
    async function saveSelectedPlace(destination, button, messageElement) {

        const placeName = destination.name || destination.display_name;
        const placeAddress = destination.display_name;

        button.disabled = true;
        button.textContent = "Saving...";

        try {

            const response = await fetch("/save-place", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    place_name: placeName,
                    place_address: placeAddress,
                    latitude: destination.lat,
                    longitude: destination.lon
                })
            });

            const result = await response.json();

            if (response.status === 401) {
                messageElement.innerHTML =
                    'Please <a href="/login">log in</a> to save this place.';

                button.disabled = false;
                button.textContent = "Save This Place";
                return;
            }

            if (!response.ok) {
                throw new Error(result.message || "Unable to save this place.");
            }

            messageElement.textContent = result.message;
            button.textContent = "Place Saved";
            button.disabled = true;

        } catch (error) {

            console.error("Save Place Error:", error);

            messageElement.textContent =
                error.message || "Unable to save this place. Please try again.";

            button.disabled = false;
            button.textContent = "Save This Place";
        }
    }

    // 9. Display selected destination and accessibility details
    function showDestination(destination) {

        const latitude = parseFloat(destination.lat);
        const longitude = parseFloat(destination.lon);

        if (!Number.isFinite(latitude) || !Number.isFinite(longitude)) {
            return;
        }

        map.setView([latitude, longitude], 16);

        const marker = destinationMarkers.find(item =>
            item.destination === destination
        );

        if (marker) {
            marker.marker.openPopup();
        }

        if (!placeDetails) return;

        const tags = destination.extratags || {};

        placeDetails.innerHTML = `
            <h3>${escapeHTML(destination.name || "Selected Location")}</h3>

            <p>${escapeHTML(destination.display_name || "")}</p>

            <button
                type="button"
                id="savePlaceButton"
                class="save-place-btn"
            >
                Save This Place
            </button>

            <p id="savePlaceMessage" class="save-place-message"></p>

            <h3>Accessibility Information</h3>

            <div class="accessibility-list">

                <p>
                    <strong>Wheelchair Access:</strong><br>
                    ${getAccessibilityStatus(tags.wheelchair)}
                </p>

                <p>
                    <strong>Accessible Toilets:</strong><br>
                    ${getAccessibilityStatus(tags["toilets:wheelchair"])}
                </p>

                <p>
                    <strong>Accessible Parking:</strong><br>
                    ${getAccessibilityStatus(tags["parking:wheelchair"])}
                </p>

                <p>
                    <strong>Elevator:</strong><br>
                    ${getAccessibilityStatus(tags.elevator)}
                </p>

                <p>
                    <strong>Wheelchair Ramp:</strong><br>
                    ${getAccessibilityStatus(tags["ramp:wheelchair"])}
                </p>

            </div>

            <p class="accessibility-source-note">
                Source: OpenStreetMap community map data.
                Missing information means the detail has not been listed.
                Map entries are not necessarily independently verified.
            </p>
        `;

        // Connect Save button
        const saveButton = document.getElementById("savePlaceButton");
        const saveMessage = document.getElementById("savePlaceMessage");

        if (saveButton && saveMessage) {
            saveButton.addEventListener("click", () => {
                saveSelectedPlace(destination, saveButton, saveMessage);
            });
        }
    }

    // 10. Search destination
    async function searchDestination() {

        if (!searchInput || !searchButton) return;

        const place = searchInput.value.trim();

        if (!place) {
            statusMessage.textContent = "Please enter a destination.";
            return;
        }

        const timeSinceLastSearch = Date.now() - lastSearchTime;

        if (timeSinceLastSearch < 1100) {
            await new Promise(resolve =>
                setTimeout(resolve, 1100 - timeSinceLastSearch)
            );
        }

        lastSearchTime = Date.now();

        searchButton.disabled = true;
        statusMessage.textContent = "Searching for locations...";
        resultSelector.style.display = "none";

        try {

            const params = new URLSearchParams({
                q: place,
                format: "jsonv2",
                limit: "5",
                addressdetails: "1",
                extratags: "1"
            });

            const response = await fetch(
                `https://nominatim.openstreetmap.org/search?${params}`
            );

            if (!response.ok) {
                throw new Error("Search service unavailable.");
            }

            const results = await response.json();

            if (results.length === 0) {
                statusMessage.textContent =
                    "No locations found. Try another search.";
                return;
            }

            destinationMarkers.forEach(item => {
                map.removeLayer(item.marker);
            });

            destinationMarkers = [];
            resultSelector.innerHTML = "";

            results.forEach((destination, index) => {

                const latitude = parseFloat(destination.lat);
                const longitude = parseFloat(destination.lon);

                if (!Number.isFinite(latitude) ||
                    !Number.isFinite(longitude)) {
                    return;
                }

                const option = document.createElement("option");
                option.value = index;
                option.textContent =
                    destination.name || destination.display_name;

                resultSelector.appendChild(option);

                const marker = L.marker([latitude, longitude]).addTo(map);

                marker.bindPopup(
                    `<strong>${escapeHTML(destination.name || destination.display_name)}</strong>`
                );

                marker.on("click", () => {
                    resultSelector.value = index;
                    showDestination(destination);
                });

                destinationMarkers.push({
                    marker: marker,
                    destination: destination,
                    index: index
                });
            });

            if (destinationMarkers.length === 0) {
                statusMessage.textContent = "No valid locations found.";
                return;
            }

            resultSelector.style.display = "block";

            const markerGroup = L.featureGroup(
                destinationMarkers.map(item => item.marker)
            );

            map.fitBounds(markerGroup.getBounds(), {
                padding: [40, 40],
                maxZoom: 15
            });

            showDestination(destinationMarkers[0].destination);

            statusMessage.textContent =
                destinationMarkers.length + " matching location(s) found.";

        } catch (error) {

            console.error("Destination search error:", error);

            statusMessage.textContent =
                "Unable to search right now. Please try again.";

        } finally {
            searchButton.disabled = false;
        }
    }

    // 11. Select a search result
    resultSelector.addEventListener("change", () => {

        const selectedIndex = Number(resultSelector.value);

        const selected = destinationMarkers.find(
            item => item.index === selectedIndex
        );

        if (selected) {
            showDestination(selected.destination);
        }
    });

    // 12. Current location detection
    if (currentLocationButton) {

        currentLocationButton.addEventListener("click", () => {

            if (!navigator.geolocation) {
                statusMessage.textContent =
                    "Your browser does not support location detection.";
                return;
            }

            currentLocationButton.disabled = true;
            statusMessage.textContent = "Finding your current location...";

            navigator.geolocation.getCurrentPosition(

                position => {

                    const latitude = position.coords.latitude;
                    const longitude = position.coords.longitude;
                    const userPosition = [latitude, longitude];

                    map.setView(userPosition, 16);

                    if (currentLocationMarker) {
                        map.removeLayer(currentLocationMarker);
                    }

                    if (currentLocationCircle) {
                        map.removeLayer(currentLocationCircle);
                    }

                    currentLocationMarker = L.marker(userPosition)
                        .addTo(map)
                        .bindPopup("Your current location")
                        .openPopup();

                    currentLocationCircle = L.circle(userPosition, {
                        radius: position.coords.accuracy,
                        color: "#1976bd",
                        fillOpacity: 0.12
                    }).addTo(map);

                    statusMessage.textContent =
                        "Your current location was found.";

                    currentLocationButton.disabled = false;
                },

                error => {

                    if (error.code === 1) {
                        statusMessage.textContent =
                            "Location permission was denied.";
                    } else if (error.code === 2) {
                        statusMessage.textContent =
                            "Your location is unavailable.";
                    } else {
                        statusMessage.textContent =
                            "Location request timed out. Please try again.";
                    }

                    currentLocationButton.disabled = false;
                },

                {
                    enableHighAccuracy: true,
                    timeout: 15000,
                    maximumAge: 0
                }
            );
        });
    }

    // 13. Get coordinates for route planning
    async function getCoordinates(place) {

        const params = new URLSearchParams({
            q: place,
            format: "json",
            limit: "1"
        });

        const response = await fetch(
            `https://nominatim.openstreetmap.org/search?${params}`
        );

        if (!response.ok) {
            throw new Error("Location search failed.");
        }

        const results = await response.json();

        if (!results.length) {
            throw new Error(`Location not found: ${place}`);
        }

        return [
            parseFloat(results[0].lon),
            parseFloat(results[0].lat)
        ];
    }

    // 14. Calculate and display route
    async function calculateRoute() {

        if (!routeStartInput || !routeDestinationInput || !routeStatus) {
            return;
        }

        const start = routeStartInput.value.trim();
        const destination = routeDestinationInput.value.trim();

        if (!start || !destination) {
            routeStatus.textContent =
                "Please enter both starting location and destination.";
            return;
        }

        if (getRouteButton) {
            getRouteButton.disabled = true;
        }

        routeStatus.textContent =
            "Finding locations and calculating route...";

        try {

            const startCoordinates = await getCoordinates(start);

            await new Promise(resolve => setTimeout(resolve, 1100));

            const endCoordinates = await getCoordinates(destination);

            const routeResponse = await fetch(
                `https://router.project-osrm.org/route/v1/driving/` +
                `${startCoordinates[0]},${startCoordinates[1]};` +
                `${endCoordinates[0]},${endCoordinates[1]}` +
                `?overview=full&geometries=geojson`
            );

            if (!routeResponse.ok) {
                throw new Error("Routing service unavailable.");
            }

            const routeData = await routeResponse.json();

            if (routeData.code !== "Ok" || !routeData.routes.length) {
                throw new Error("No road route could be found.");
            }

            const route = routeData.routes[0];

            if (routeLayer) {
                map.removeLayer(routeLayer);
            }

            if (routeMarkers) {
                map.removeLayer(routeMarkers);
            }

            routeLayer = L.geoJSON(route.geometry, {
                style: {
                    color: "#176b87",
                    weight: 6,
                    opacity: 0.85
                }
            }).addTo(map);

            routeMarkers = L.layerGroup([
                L.marker([
                    startCoordinates[1],
                    startCoordinates[0]
                ]).bindPopup("Starting Location"),

                L.marker([
                    endCoordinates[1],
                    endCoordinates[0]
                ]).bindPopup("Destination")
            ]).addTo(map);

            map.fitBounds(routeLayer.getBounds(), {
                padding: [40, 40]
            });

            const distance = (route.distance / 1000).toFixed(2);
            const duration = Math.round(route.duration / 60);

            routeStatus.textContent =
                `Distance: ${distance} km | Estimated driving time: ${duration} minutes. ` +
                "This is a standard road route, not a verified accessible route.";

        } catch (error) {

            console.error("Route calculation error:", error);

            routeStatus.textContent =
                error.message || "Unable to calculate the route. Please try again.";

        } finally {

            if (getRouteButton) {
                getRouteButton.disabled = false;
            }
        }
    }

    // 15. Route button
    if (getRouteButton) {
        getRouteButton.addEventListener("click", calculateRoute);
    }

    // 16. Search button
    if (searchButton) {
        searchButton.addEventListener("click", searchDestination);
    }

    // 17. Search using Enter
    if (searchInput) {
        searchInput.addEventListener("keydown", event => {

            if (event.key === "Enter") {
                searchDestination();
            }

        });
    }

} else {
    console.error("Map container or Leaflet library not found.");
}
