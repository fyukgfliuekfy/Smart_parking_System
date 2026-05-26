document.addEventListener('DOMContentLoaded', () => {
    // Configuration
    const zones = [
        { id: 'A', prefix: 'A', capacity: 16, pricePerHour: 5 },
        { id: 'B', prefix: 'B', capacity: 24, pricePerHour: 3 }
    ];
    
    // State
    const parkingState = {};
    let revenue = 0;
    let totalSpots = 0;

    // Elements
    const gridA = document.getElementById('grid-a');
    const gridB = document.getElementById('grid-b');
    const elTotal = document.getElementById('total-spots');
    const elAvailable = document.getElementById('available-spots');
    const elOccupied = document.getElementById('occupied-spots');
    const elRevenue = document.getElementById('revenue');
    const timeDisplay = document.getElementById('time-display');

    // Initialize clock
    setInterval(() => {
        const now = new Date();
        timeDisplay.textContent = now.toLocaleTimeString('en-US', { hour12: false });
    }, 1000);

    // Initialize Grid
    function initParking() {
        zones.forEach(zone => {
            const grid = zone.id === 'A' ? gridA : gridB;
            totalSpots += zone.capacity;
            
            for (let i = 1; i <= zone.capacity; i++) {
                const spotId = `${zone.prefix}${i}`;
                const isTaken = Math.random() > 0.6; // Random initial state
                
                parkingState[spotId] = {
                    id: spotId,
                    zone: zone.id,
                    isTaken: isTaken,
                    parkTime: isTaken ? new Date(Date.now() - Math.random() * 7200000) : null
                };

                const spotEl = document.createElement('div');
                spotEl.className = `spot ${isTaken ? 'taken' : 'free'}`;
                spotEl.id = `spot-${spotId}`;
                spotEl.innerHTML = `<span>${spotId}</span>`;
                
                // Add click listener to toggle state (simulate car enter/exit)
                spotEl.addEventListener('click', () => toggleSpot(spotId));
                
                grid.appendChild(spotEl);
            }
        });
        
        updateStats();
    }

    // Toggle Spot State
    function toggleSpot(spotId) {
        const spot = parkingState[spotId];
        const spotEl = document.getElementById(`spot-${spotId}`);
        const zoneConfig = zones.find(z => z.id === spot.zone);

        if (spot.isTaken) {
            // Car leaving
            const parkedDurationHours = (new Date() - spot.parkTime) / (1000 * 60 * 60);
            const cost = Math.max(1, Math.ceil(parkedDurationHours)) * zoneConfig.pricePerHour;
            revenue += cost;
            
            spot.isTaken = false;
            spot.parkTime = null;
            
            spotEl.className = 'spot free';
        } else {
            // Car parking
            spot.isTaken = true;
            spot.parkTime = new Date();
            
            spotEl.className = 'spot taken';
        }

        updateStats();
    }

    // Update Dashboard Statistics
    function updateStats() {
        const occupied = Object.values(parkingState).filter(s => s.isTaken).length;
        const available = totalSpots - occupied;
        
        elTotal.textContent = totalSpots;
        
        animateValue(elAvailable, parseInt(elAvailable.textContent), available, 500);
        animateValue(elOccupied, parseInt(elOccupied.textContent), occupied, 500);
        animateValue(elRevenue, parseInt(elRevenue.textContent.replace('$', '')), revenue, 500, '$');
    }

    // Smooth number animation
    function animateValue(obj, start, end, duration, prefix = '') {
        if (start === end) return;
        let startTimestamp = null;
        const step = (timestamp) => {
            if (!startTimestamp) startTimestamp = timestamp;
            const progress = Math.min((timestamp - startTimestamp) / duration, 1);
            const current = Math.floor(progress * (end - start) + start);
            obj.textContent = prefix + current;
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                obj.textContent = prefix + end;
            }
        };
        window.requestAnimationFrame(step);
    }

    // Initial load
    initParking();
});
